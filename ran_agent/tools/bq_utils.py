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


"""Utilities for interacting with BigQuery."""

import datetime
import json

from google.adk import tools
from google.cloud import bigquery
import requests


datetime = datetime.datetime
ToolContext = tools.ToolContext


class BigQueryTool:
  """A tool for interacting with BigQuery.

  This class provides methods for querying data, listing datasets and tables,
  retrieving table schemas, and finding anomalies.
  """

  def __init__(self, project_id, timeout=10):
    """Initializes the BigQueryTool with a project ID and timeout.

    Args:
        project_id: The ID of the Google Cloud project.
        timeout: The timeout for API requests in seconds.
    """
    self.project_id = project_id
    self.client = bigquery.Client(project=project_id)
    self.timeout = timeout


  def create_table(self, dataset_id: str, table_id: str, schema: list[str]):
    """Creates a BigQuery table with the given schema.
    """
    table_ref = self.client.dataset(dataset_id, project=self.project_id).table(
        table_id
    )
    table = bigquery.Table(table_ref, schema=schema)
    table = self.client.create_table(table)
    print(f"Created table: {table.reference}")
    return table

  def add_new_rows_to_table(
      self, dataset_id: str, table_id: str, rows
  ):
    """Adds new rows to a BigQuery table."""
    table_ref = self.client.dataset(dataset_id, project=self.project_id).table(
        table_id
    )
    errors = self.client.insert_rows(table_ref, rows)
    if errors:
      print(f"Errors inserting rows: {errors}")
    else:
      print(f"Successfully inserted {len(rows)} rows.")


  def run_query(self, query: str):
    """Runs a BigQuery query and returns the results.
    """
    job = self.client.query(query)
    result = job.result()
    return result


  def query_data(self, query: str, max_results: int = 10):
    """Executes a BigQuery SQL query and returns the results.

    Args:
        query: The SQL query to execute.
        max_results: The maximum number of rows to return.

    Returns:
        A JSON string representing the query results, or an error message if an
        issue occurs.
    """
    #print(f"Executing BigQuery query: {query}")
    try:
      job_config = bigquery.QueryJobConfig()
      job_config.maximum_bytes_billed = (
          10**9
      )  # Optional: Set a limit on the bytes billed

      transport = requests.adapters.HTTPAdapter(
          max_retries=3
      )  # Add max retries
      self.client._http.mount("https://", transport)  # Mount the transport.
      self.client._http.timeout = self.timeout  # Set the timeout.

      query_job = self.client.query(
          query, job_config=job_config
      )  # Make an API request.

      results = query_job.result(
          max_results=max_results
      )  # Waits for the query to finish.

      row_list = []
      for row in results:
        row_dict = dict(row.items())
        row_list.append(row_dict)

      # print(f"Query results: {row_list}")
      return json.dumps(
          row_list, indent=2, default=str
      )  # Use default=str to handle non-serializable types like datetime

    except Exception as e:
      return json.dumps({"error": str(e)})

  def list_datasets(self):
    """Lists all datasets in the project.

    Returns:
        A list of dataset IDs, or an error message if an issue occurs.
    """
    print(f"Listing datasets in project: {self.project_id}")
    try:
      datasets = list(self.client.list_datasets(project=self.project_id))
      if not datasets:
        print("No datasets found.")
        return []
      dataset_ids = [dataset.dataset_id for dataset in datasets]
      print(f"Datasets found: {dataset_ids}")
      return dataset_ids
    except Exception as e:
      return json.dumps({"error": str(e)})

  def get_table_description(self, dataset_id: str, table_id: str):
    """Retrieves the description of a BigQuery table.

    Args:
        dataset_id: The ID of the dataset.
        table_id: The ID of the table.

    Returns:
        A JSON string representing the table description, or an error message if
        an issue occurs.
    """
    print(
        "Getting description for table:"
        f" {self.project_id}.{dataset_id}.{table_id}"
    )
    try:
      table_ref = self.client.dataset(
          dataset_id, project=self.project_id
      ).table(table_id)
      table = self.client.get_table(table_ref)
      description = table.description
      print(f"Description: {description}")
      return json.dumps({"description": description})
    except Exception as e:
      return json.dumps({"error": str(e)})

  # --- NEW METHODS FOR SCHEMA RETRIEVAL ---

  def list_tables(self, dataset_id: str):
    """Lists all tables in a specific BigQuery dataset.

    Args:
        dataset_id: The ID of the dataset.

    Returns:
        A list of table IDs, or an error message if an issue occurs.
    """
    print(f"Listing tables in dataset: {self.project_id}.{dataset_id}")
    try:
      tables = list(self.client.list_tables(dataset_id))
      if not tables:
        print(f"No tables found in dataset {dataset_id}.")
        return []
      table_ids = [table.table_id for table in tables]
      print(f"Tables found in {dataset_id}: {table_ids}")
      return table_ids
    except Exception as e:
      return json.dumps({"error": str(e)})

  def _format_schema_field(self, field):
    """Recursively formats a SchemaField object into a dictionary.

    Args:
        field: A SchemaField object.

    Returns:
        A dictionary representing the schema field.
    """
    field_dict = {
        "name": field.name,
        "type": field.field_type,  # 'type' is a reserved keyword
        "mode": field.mode,
        "description": field.description,
    }
    if field.fields:  # If it's a RECORD type, recursively format nested fields
      field_dict["fields"] = [
          self._format_schema_field(f) for f in field.fields
      ]
    return field_dict

  def get_table_schema(self, dataset_id: str, table_id: str):
    """Retrieves the schema of a specific BigQuery table.

    Args:
        dataset_id: The ID of the dataset.
        table_id: The ID of the table.

    Returns:
        A JSON string representing the table schema, or an error message if an
        issue occurs.
    """
    print(
        f"Getting schema for table: {self.project_id}.{dataset_id}.{table_id}"
    )
    try:
      table_ref = self.client.dataset(
          dataset_id, project=self.project_id
      ).table(table_id)
      table = self.client.get_table(table_ref)

      # Convert schema fields to a serializable format
      schema_list = [self._format_schema_field(field) for field in table.schema]

      #print(f"Schema for {table_id}: {json.dumps(schema_list, indent=2)}")
      return json.dumps(schema_list, indent=2)
    except Exception as e:
      return json.dumps({"error": str(e)})

  def get_all_table_schemas_in_dataset(self, dataset_id: str):
    """Retrieves the schema for all tables within a specified BigQuery dataset.

    Args:
        dataset_id: The ID of the dataset.

    Returns a dictionary where keys are table IDs and values are their schemas.
    Returns:
        A JSON string representing the schemas of all tables in the dataset, or
        an error message if an issue occurs.
    """
    print(
        f"Getting all table schemas in dataset: {self.project_id}.{dataset_id}"
    )
    all_schemas = {}
    table_ids = self.list_tables(dataset_id)

    if (
        isinstance(table_ids, str) and "error" in table_ids
    ):  # Handle error from list_tables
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
      except Exception as e:
        all_schemas[table_id] = {"error": str(e)}

    return json.dumps(all_schemas, indent=2)

  def get_all_table_schemas_in_project(self):
    """Retrieves the schema for all tables across all datasets in the project.


    Returns a dictionary where keys are dataset IDs and values are dictionaries
    of table IDs to their schemas within that dataset.
    Returns:
        A JSON string representing the schemas of all tables in the project, or
        an error message if an issue occurs.
    """
    print(f"Getting all table schemas in project: {self.project_id}")
    full_project_schemas = {}
    dataset_ids = self.list_datasets()

    if (
        isinstance(dataset_ids, str) and "error" in dataset_ids
    ):  # Handle error from list_datasets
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
      except Exception as e:
        full_project_schemas[dataset_id] = {"error": str(e)}

    return json.dumps(full_project_schemas, indent=2)


# --- Helper function for direct access, consistent with your existing pattern ---
def bigquery_get_all_table_schemas_in_project(project_id: str):
  """Grabs the schema of all tables across all datasets in the specified BigQuery project.

  Args:
      project_id (str): The ID of the GCP project.

  Returns:
      str: A JSON string representing the schemas of all tables,
           or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_all_table_schemas_in_project()


def bigquery_get_all_table_schemas_in_dataset(project_id: str, dataset_id: str):
  """Grabs the schema of all tables within a specified BigQuery dataset.

  Args:
      project_id (str): The ID of the GCP project.
      dataset_id (str): The ID of the BigQuery dataset.

  Returns:
      str: A JSON string representing the schemas of all tables in the dataset,
           or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_all_table_schemas_in_dataset(dataset_id)


def bigquery_get_table_schema(project_id: str, dataset_id: str, table_id: str):
  """Retrieves the schema of a specific BigQuery table.

  Args:
      project_id (str): The ID of the GCP project.
      dataset_id (str): The ID of the BigQuery dataset.
      table_id (str): The ID of the BigQuery table.

  Returns:
      str: A JSON string representing the table schema,
           or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).get_table_schema(dataset_id, table_id)


def bigquery_query_data(project_id: str, query: str):
  """Executes a BigQuery SQL query.

  Args:
      query (str): The SQL query to execute.
      max_results (int): The maximum number of rows to return.

  Returns:
      str: A JSON string representing the query results,
           or an error message if an issue occurs.
  """
  return BigQueryTool(project_id).query_data(query, None)


def query_counters(
    project_id: str,
    dataset_id: str,
    table_id: str,
    counters: list[str],
    start_date: str,
    end_date: str,
    tool_context: ToolContext,
):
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
      A JSON string representing the query results.
  """
  counters_clause = ", ".join(counters)
  query = (
      f"SELECT {counters_clause} FROM {project_id}.{dataset_id}.{table_id} "
      f"WHERE datetime_i BETWEEN '{start_date}' AND '{end_date}'"
  )
  print(f"Querying counters: {query}")
  data = json.loads(bigquery_query_data(project_id, query))
  tool_context.state["bq_data"] = data
  return data


def query_KPIs(
    project_id: str,
    dataset_id: str,
    table_id: str,
    kpi_clause: str,
    start_date: str,
    end_date: str,
    tool_context: ToolContext,
):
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
  print(f"Querying counters: {query}")
  data = json.loads(bigquery_query_data(project_id, query))
  tool_context.state["bq_data"] = data
  return data

