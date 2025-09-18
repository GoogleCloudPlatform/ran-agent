# Copyright 2025 Google LLC

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#     https://www.apache.org/licenses/LICENSE-2.0

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


"""This module provides utility functions for interacting with Google BigQuery.

It includes the `BigQueryTool` class, which encapsulates methods for common
BigQuery operations such as running queries, listing datasets and tables,
retrieving table schemas, and adding rows to tables. Helper functions are also
provided for direct access to schema and query functionalities.
"""


from collections.abc import Mapping, Sequence
import json
from typing import Any
from absl import logging
from google.adk import tools
from google.api_core import retry
from google.cloud import bigquery
from google.cloud import exceptions
from google.cloud.bigquery import table


class BigQueryTool:
  """A tool for interacting with BigQuery.

  This class provides methods for querying data, listing datasets and tables,
  retrieving table schemas, and finding anomalies.
  """

  def __init__(self, project_id: str, timeout: int = 10):
    """Initializes the BigQueryTool with a project ID and timeout.

    Args:
        project_id: The ID of the Google Cloud project.
        timeout: The timeout for API requests in seconds.
    """
    self.project_id = project_id
    self.client = bigquery.Client(project=project_id)
    self.timeout = timeout

  def create_table(
      self, dataset_id: str, table_id: str, schema: list[str]
  ) -> bigquery.Table:
    """Creates a BigQuery table with the given schema."""
    table_ref = self.client.dataset(dataset_id, project=self.project_id).table(
        table_id
    )
    table_obj = self.client.create_table(
        bigquery.Table(table_ref, schema=schema)
    )
    logging.info("Created table: %s", table_obj.reference)
    return table_obj

  def add_new_rows_to_table(
      self, dataset_id: str, table_id: str, rows: Sequence[Mapping[str, Any]]
  ) -> None:
    """Adds new rows to a BigQuery table."""
    table_ref = self.client.dataset(dataset_id, project=self.project_id).table(
        table_id
    )
    errors = self.client.insert_rows(
        table_ref, rows, retry=retry.Retry(deadline=self.timeout)
    )
    if errors:
      logging.error("Errors inserting rows: %s", errors)
    else:
      logging.info("Successfully inserted %d rows.", len(rows))

  def run_query(self, query: str) -> table.RowIterator:
    """Runs a BigQuery query and returns the results."""
    return self.client.query(query).result()

  def query_data(self, query: str, max_results: int = 10) -> str:
    """Executes a BigQuery SQL query and returns the results.

    Args:
        query: The SQL query to execute.
        max_results: The maximum number of rows to return.

    Returns:
        A JSON string representing the query results, or an error message if an
        issue occurs.
    """
    try:
      job_config = bigquery.QueryJobConfig()
      job_config.maximum_bytes_billed = 10**9
      query_job = self.client.query(query, job_config=job_config)
      results = query_job.result(max_results=max_results, timeout=self.timeout)
      row_list = [dict(row.items()) for row in results]

      return json.dumps(row_list, indent=2, default=str)
    except exceptions.GoogleCloudError as e:
      return json.dumps({"error": e.message})
    except ValueError as e:
      return json.dumps({"error": str(e)})

  def list_datasets(self) -> Sequence[str] | str:
    """Lists all datasets in the project.

    Returns:
        A list of dataset IDs, or an error message if an issue occurs.
    """
    logging.info("Listing datasets in project: %s", self.project_id)
    try:
      datasets = self.client.list_datasets(project=self.project_id)
      dataset_ids = [dataset.dataset_id for dataset in datasets]
      if not dataset_ids:
        logging.info("No datasets found.")
        return []
      logging.info("Datasets found: %s", dataset_ids)
      return dataset_ids
    except exceptions.GoogleCloudError as e:
      return json.dumps({"error": e.message})
    except ValueError as e:
      return json.dumps({"error": str(e)})

  def get_table_description(self, dataset_id: str, table_id: str) -> str:
    """Retrieves the description of a BigQuery table.

    Args:
        dataset_id: The ID of the dataset.
        table_id: The ID of the table.

    Returns:
        A JSON string representing the table description, or an error message if
        an issue occurs.
    """
    logging.info(
        "Getting description for table: %s.%s.%s",
        self.project_id,
        dataset_id,
        table_id,
    )
    try:
      table_ref = self.client.dataset(
          dataset_id, project=self.project_id
      ).table(table_id)
      table_obj = self.client.get_table(table_ref)
      description = table_obj.description
      logging.info("Description: %s", description)
      return json.dumps({"description": description})
    except exceptions.GoogleCloudError as e:
      return json.dumps({"error": e.message})
    except ValueError as e:
      return json.dumps({"error": str(e)})


  def list_tables(self, dataset_id: str) -> Sequence[str] | str:
    """Lists all tables in a specific BigQuery dataset.

    Args:
        dataset_id: The ID of the dataset.

    Returns:
        A list of table IDs, or an error message if an issue occurs.
    """
    logging.info(
        "Listing tables in dataset: %s.%s", self.project_id, dataset_id
    )
    try:
      tables = self.client.list_tables(dataset_id)
      table_ids = [table.table_id for table in tables]
      if not table_ids:
        logging.info("No tables found in dataset %s.", dataset_id)
        return []
      logging.info("Tables found in %s: %s", dataset_id, table_ids)
      return table_ids
    except exceptions.GoogleCloudError as e:
      return json.dumps({"error": e.message})
    except ValueError as e:
      return json.dumps({"error": str(e)})

  def _format_schema_field(self, field: bigquery.SchemaField) -> dict[str, Any]:
    """Recursively formats a SchemaField object into a dictionary.

    Args:
        field: A SchemaField object.

    Returns:
        A dictionary representing the schema field.
    """
    field_dict = {
        "name": field.name,
        "type": field.field_type, 
        "mode": field.mode,
        "description": field.description,
        "fields": [],
    }
    if field.fields:
      field_dict["fields"] = [
          self._format_schema_field(f) for f in field.fields
      ]
    return field_dict

  def get_table_schema(self, dataset_id: str, table_id: str) -> str:
    """Retrieves the schema of a specific BigQuery table.

    Args:
        dataset_id: The ID of the dataset.
        table_id: The ID of the table.

    Returns:
        A JSON string representing the table schema, or an error message if an
        issue occurs.
    """
    logging.info(
        "Getting schema for table: %s.%s.%s",
        self.project_id,
        dataset_id,
        table_id,
    )
    try:
      table_ref = self.client.dataset(
          dataset_id, project=self.project_id
      ).table(table_id)
      table_obj = self.client.get_table(table_ref)

      schema_list = [
          self._format_schema_field(field) for field in table_obj.schema
      ]

      return json.dumps(schema_list, indent=2)
    except exceptions.GoogleCloudError as e:
      return json.dumps({"error": e.message})
    except ValueError as e:
      return json.dumps({"error": str(e)})

  def get_all_table_schemas_in_dataset(self, dataset_id: str) -> str:
    """Retrieves the schema for all tables within a specified BigQuery dataset.

    Args:
        dataset_id: The ID of the dataset.

    Returns:
        A JSON string representing the schemas of all tables in the dataset, or
        an error message if an issue occurs. The returned JSON is a dictionary
        where keys are table IDs and values are their schemas.
    """
    logging.info(
        "Getting all table schemas in dataset: %s.%s",
        self.project_id,
        dataset_id,
    )
    all_schemas = {}
    table_ids = self.list_tables(dataset_id)

    if isinstance(table_ids, str) and "error" in table_ids:
      return table_ids

    for table_id in table_ids:
      schema_json = self.get_table_schema(dataset_id, table_id)
      try:
        schema_data = json.loads(schema_json)
        all_schemas[table_id] = schema_data
      except json.JSONDecodeError:
        all_schemas[table_id] = {
            "error": "Failed to parse schema JSON for " + table_id
        }
      except exceptions.GoogleCloudError as e:
        all_schemas[table_id] = {"error": e.message}
      except ValueError as e:
        all_schemas[table_id] = {"error": str(e)}

    return json.dumps(all_schemas, indent=2)

  def get_all_table_schemas_in_project(self) -> str:
    """Retrieves the schema for all tables across all datasets in the project.


    Returns a dictionary where keys are dataset IDs and values are dictionaries
    of table IDs to their schemas within that dataset.
    Returns:
        A JSON string representing the schemas of all tables in the project, or
        an error message if an issue occurs.
    """
    logging.info("Getting all table schemas in project: %s", self.project_id)
    full_project_schemas = {}
    dataset_ids = self.list_datasets()

    if isinstance(dataset_ids, str) and "error" in dataset_ids:
      return dataset_ids

    for dataset_id in dataset_ids:
      dataset_schemas_json = self.get_all_table_schemas_in_dataset(dataset_id)
      try:
        dataset_schemas = json.loads(dataset_schemas_json)
        full_project_schemas[dataset_id] = dataset_schemas
      except json.JSONDecodeError:
        full_project_schemas[dataset_id] = {
            "error": "Failed to parse dataset schemas JSON for " + dataset_id
        }
      except exceptions.GoogleCloudError as e:
        full_project_schemas[dataset_id] = {"error": e.message}
      except ValueError as e:
        full_project_schemas[dataset_id] = {"error": str(e)}

    return json.dumps(full_project_schemas, indent=2)


def bigquery_get_all_table_schemas_in_project(project_id: str) -> str:
  """Grabs the schema of all tables across all datasets in the specified BigQuery project.

  Args:
      project_id: The ID of the GCP project.

  Returns:
      A JSON string representing the schemas of all tables,
      or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_all_table_schemas_in_project()


def bigquery_get_all_table_schemas_in_dataset(
    project_id: str, dataset_id: str
) -> str:
  """Grabs the schema of all tables within a specified BigQuery dataset.

  Args:
      project_id: The ID of the GCP project.
      dataset_id: The ID of the BigQuery dataset.

  Returns:
      A JSON string representing the schemas of all tables in the dataset,
      or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_all_table_schemas_in_dataset(dataset_id)


def bigquery_get_table_schema(
    project_id: str, dataset_id: str, table_id: str
) -> str:
  """Retrieves the schema of a specific BigQuery table.

  Args:
      project_id: The ID of the GCP project.
      dataset_id: The ID of the BigQuery dataset.
      table_id: The ID of the BigQuery table.

  Returns:
      A JSON string representing the table schema,
      or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_table_schema(dataset_id, table_id)


def bigquery_query_data(project_id: str, query: str) -> str:
  """Executes a BigQuery SQL query.

  Args:
      project_id: The ID of the GCP project.
      query: The SQL query to execute.

  Returns:
      A JSON string representing the query results,
      or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).query_data(query, None)


def query_counters(
    project_id: str,
    dataset_id: str,
    table_id: str,
    counters: Sequence[str],
    start_date: str,
    end_date: str,
    tool_context: tools.ToolContext,
) -> Mapping[str, Any]:
  """Queries the KPI data from BigQuery.

  Args:
      project_id: The ID of the Google Cloud project.
      dataset_id: The ID of the dataset.
      table_id: The ID of the table.
      counters: A list of counters to query.
      start_date: The start date for the query.
      end_date: The end date for the query.
      tool_context: The tool context.

  Returns:
      A dictionary representing the query results.
  """
  counters_clause = ", ".join(counters)
  query = (
      f"SELECT {counters_clause} FROM {project_id}.{dataset_id}.{table_id} "
      f"WHERE datetime_i BETWEEN '{start_date}' AND '{end_date}'"
  )
  logging.info("Querying counters: %s", query)
  data = json.loads(bigquery_query_data(project_id, query))
  tool_context.state["bq_data"] = data
  return data


def query_kpis(
    project_id: str,
    dataset_id: str,
    table_id: str,
    kpi_clause: str,
    start_date: str,
    end_date: str,
    tool_context: tools.ToolContext,
) -> dict[str, Any]:
  """Queries the KPI data from BigQuery.

  Args:
      project_id: The ID of the Google Cloud project.
      dataset_id: The ID of the dataset.
      table_id: The ID of the table.
      kpi_clause: The KPI clause to query.
      start_date: The start date for the query.
      end_date: The end date for the query.
      tool_context: The tool context.

  Returns:
      A JSON string representing the query results.
  """
  query = (
      f"SELECT {kpi_clause} FROM {project_id}.{dataset_id}.{table_id} "
      f"WHERE datetime_i BETWEEN '{start_date}' AND '{end_date}'"
  )
  logging.info("Querying counters: %s", query)
  data = json.loads(bigquery_query_data(project_id, query))
  tool_context.state["bq_data"] = data
  return data
