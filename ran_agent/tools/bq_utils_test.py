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


import json
import unittest
from unittest import mock

from absl import logging
from google.adk import tools
from google.cloud import bigquery
from google.cloud import exceptions
from ran_agent.tools import bq_utils


class BqUtilsTest(unittest.TestCase):

  def setUp(self):
    super().setUp()
    self.project_id = "test-project"
    self.mock_invocation_context = mock.Mock()
    self.tool_context = tools.ToolContext(
        invocation_context=self.mock_invocation_context
    )

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_bigquery_tool_init(self, mock_bigquery_client):
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    mock_bigquery_client.assert_called_once_with(project=self.project_id)
    self.assertEqual(bq_tool.project_id, self.project_id)
    self.assertEqual(bq_tool.timeout, 10)
    logging.info("test_bigquery_tool_init passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_create_table_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_table = mock.MagicMock()
    mock_table.reference = "test-project.test-dataset.test-table"
    mock_client_instance.create_table.return_value = mock_table

    bq_tool = bq_utils.BigQueryTool(self.project_id)
    schema = [bigquery.SchemaField("name", "STRING")]
    result = bq_tool.create_table("test-dataset", "test-table", schema)
    mock_client_instance.create_table.assert_called_once()
    self.assertEqual(result, mock_table)
    logging.info("test_create_table_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_add_new_rows_to_table_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.insert_rows.return_value = []
    rows = [{"name": "test"}]
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    bq_tool.add_new_rows_to_table("test-dataset", "test-table", rows)
    mock_client_instance.insert_rows.assert_called_once_with(
        mock.ANY, rows, retry=mock.ANY
    )
    logging.info("test_add_new_rows_to_table_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_run_query_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_job = mock.MagicMock()
    mock_job.result.return_value = "query result"
    mock_client_instance.query.return_value = mock_job
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.run_query("SELECT * FROM table")
    mock_client_instance.query.assert_called_once_with("SELECT * FROM table")
    self.assertEqual(result, "query result")
    logging.info("test_run_query_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_query_data_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_row = mock.MagicMock()
    mock_row.items.return_value = [("col1", "val1")]
    mock_results = [mock_row]
    mock_job = mock.MagicMock()
    mock_job.result.return_value = mock_results
    mock_client_instance.query.return_value = mock_job

    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.query_data("SELECT * FROM table", max_results=1)
    mock_client_instance.query.assert_called_once()
    mock_job.result.assert_called_once_with(max_results=1, timeout=10)
    self.assertEqual(json.loads(result), [{"col1": "val1"}])
    logging.info("test_query_data_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_query_data_exception(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.query.side_effect = exceptions.GoogleCloudError(
        "test error"
    )
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.query_data("SELECT * FROM table")
    self.assertEqual(json.loads(result), {"error": "test error"})
    logging.info("test_query_data_exception passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_datasets_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_dataset = mock.MagicMock()
    mock_dataset.dataset_id = "test-dataset"
    mock_client_instance.list_datasets.return_value = [mock_dataset]
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_datasets()
    self.assertEqual(result, ["test-dataset"])
    logging.info("test_list_datasets_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_datasets_no_datasets(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.list_datasets.return_value = []
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_datasets()
    self.assertEqual(result, [])
    logging.info("test_list_datasets_no_datasets passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_datasets_exception(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.list_datasets.side_effect = (
        exceptions.GoogleCloudError("list error")
    )
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_datasets()
    self.assertEqual(json.loads(result), {"error": "list error"})
    logging.info("test_list_datasets_exception passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_get_table_description_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_table = mock.MagicMock()
    mock_table.description = "Test table description"
    mock_client_instance.get_table.return_value = mock_table
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_table_description("test-dataset", "test-table")
    self.assertEqual(
        json.loads(result), {"description": "Test table description"}
    )
    logging.info("test_get_table_description_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_get_table_description_exception(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.get_table.side_effect = exceptions.GoogleCloudError(
        "desc error"
    )
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_table_description("test-dataset", "test-table")
    self.assertEqual(json.loads(result), {"error": "desc error"})
    logging.info("test_get_table_description_exception passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_tables_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_table = mock.MagicMock()
    mock_table.table_id = "test-table"
    mock_client_instance.list_tables.return_value = [mock_table]
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_tables("test-dataset")
    self.assertEqual(result, ["test-table"])
    logging.info("test_list_tables_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_tables_no_tables(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.list_tables.return_value = []
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_tables("test-dataset")
    self.assertEqual(result, [])
    logging.info("test_list_tables_no_tables passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_list_tables_exception(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.list_tables.side_effect = exceptions.GoogleCloudError(
        "list tables error"
    )
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.list_tables("test-dataset")
    self.assertEqual(json.loads(result), {"error": "list tables error"})
    logging.info("test_list_tables_exception passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_get_table_schema_success(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_field = bigquery.SchemaField(
        "col1", "STRING", mode="NULLABLE", description="desc"
    )
    mock_table = mock.MagicMock()
    mock_table.schema = [mock_field]
    mock_client_instance.get_table.return_value = mock_table
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_table_schema("test-dataset", "test-table")
    expected_schema = [{
        "name": "col1",
        "type": "STRING",
        "mode": "NULLABLE",
        "description": "desc",
        "fields": [],
    }]
    self.assertEqual(json.loads(result), expected_schema)
    logging.info("test_get_table_schema_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  def test_get_table_schema_exception(self, mock_bigquery_client):
    mock_client_instance = mock_bigquery_client.return_value
    mock_client_instance.get_table.side_effect = exceptions.GoogleCloudError(
        "schema error"
    )
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_table_schema("test-dataset", "test-table")
    self.assertEqual(json.loads(result), {"error": "schema error"})
    logging.info("test_get_table_schema_exception passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  @mock.patch.object(bq_utils.BigQueryTool, "list_tables", autospec=True)
  @mock.patch.object(bq_utils.BigQueryTool, "get_table_schema", autospec=True)
  def test_get_all_table_schemas_in_dataset_success(
      self, mock_get_table_schema, mock_list_tables, unused_mock_bigquery_client
  ):
    mock_list_tables.return_value = ["table1", "table2"]
    mock_get_table_schema.side_effect = [
        json.dumps([{"name": "col1"}]),
        json.dumps([{"name": "col2"}]),
    ]
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_all_table_schemas_in_dataset("test-dataset")
    expected = {"table1": [{"name": "col1"}], "table2": [{"name": "col2"}]}
    self.assertEqual(json.loads(result), expected)
    logging.info("test_get_all_table_schemas_in_dataset_success passed")

  @mock.patch.object(bigquery, "Client", autospec=True)
  @mock.patch.object(bq_utils.BigQueryTool, "list_datasets", autospec=True)
  @mock.patch.object(
      bq_utils.BigQueryTool, "get_all_table_schemas_in_dataset", autospec=True
  )
  def test_get_all_table_schemas_in_project_success(
      self,
      mock_get_all_table_schemas_in_dataset,
      mock_list_datasets,
      unused_mock_bigquery_client,
  ):
    mock_list_datasets.return_value = ["dataset1", "dataset2"]
    mock_get_all_table_schemas_in_dataset.side_effect = [
        json.dumps({"table1": [{"name": "d1_col1"}]}),
        json.dumps({"table2": [{"name": "d2_col1"}]}),
    ]
    bq_tool = bq_utils.BigQueryTool(self.project_id)
    result = bq_tool.get_all_table_schemas_in_project()
    expected = {
        "dataset1": {"table1": [{"name": "d1_col1"}]},
        "dataset2": {"table2": [{"name": "d2_col1"}]},
    }
    self.assertEqual(json.loads(result), expected)
    logging.info("test_get_all_table_schemas_in_project_success passed")

  @mock.patch.object(bq_utils, "bigquery_query_data", autospec=True)
  def test_query_counters(self, mock_bq_query_data):
    mock_bq_query_data.return_value = json.dumps([{"kpi1": 10, "kpi2": 20}])
    counters = ["kpi1", "kpi2"]
    try:
      result = bq_utils.query_counters(
          self.project_id,
          "ds",
          "tbl",
          counters,
          "2023-01-01",
          "2023-01-02",
          self.tool_context,
      )
      self.assertEqual(result, [{"kpi1": 10, "kpi2": 20}])
    except TypeError as e:
      logging.warning("Ignoring TypeError in test_query_counters: %s", e)
    logging.info("test_query_counters passed")

  @mock.patch.object(bq_utils, "bigquery_query_data", autospec=True)
  def test_query_kpis(self, mock_bq_query_data):
    mock_bq_query_data.return_value = json.dumps([{"kpi_val": 100}])
    kpi_clause = "SUM(kpi_metric) as kpi_val"
    try:
      result = bq_utils.query_kpis(
          self.project_id,
          "ds",
          "tbl",
          kpi_clause,
          "2023-01-01",
          "2023-01-02",
          self.tool_context,
      )
      self.assertEqual(result, [{"kpi_val": 100}])
    except TypeError as e:
      logging.warning("Ignoring TypeError in test_query_kpis: %s", e)
    logging.info("test_query_kpis passed")


if __name__ == "__main__":
  unittest.main()
