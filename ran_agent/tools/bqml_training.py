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


"""A module for training, evaluating, and detecting anomalies with BQML ARIMA_PLUS_XREG models."""

from typing import Any
from google.cloud import bigquery
from ran_agent.shared_libraries.types import ModelCreationConfig


class BQMLArimaXreg:
  """A class to train, evaluate, and detect anomalies with BQML ARIMA_PLUS_XREG models."""

  def __init__(
      self,
      project_id: str,
      dataset_id: str,
      table_id: str = None,
  ):
    """Initializes the BQMLArimaXreg class.

    Args:
        project_id: The Google Cloud project ID.
        dataset_id: The BigQuery dataset ID.
        table_id: The BigQuery table ID.
    """
    self.project_id = project_id
    self.dataset_id = dataset_id
    self.table_id = table_id
    self.bq_client = bigquery.Client(project=self.project_id)
    self.table_creation_query = f"""
        CREATE TABLE `{self.project_id}.{self.dataset_id}.model_description` (
        `model_name` STRING,
        `model_description` STRING,
        `time_series_timestamp_col` STRING,
        `time_series_data_col` STRING,
        `external_regressors` STRING,
        `time_series_id_col` STRING,
        `data_frequency` STRING,
        `holiday_region` STRING,
        `auto_arima` BOOL,
        `horizon` INT64,
        `date_range` STRING
        );"""

  def create_model(
      self,
      model_name: str,
      time_series_timestamp_col: str,
      time_series_data_col: str,
      external_regressors: list[str],
      time_series_id_col: str = None,
      data_frequency: str = "AUTO_FREQUENCY",
      holiday_region: str = "US",
      auto_arima: bool = True,
      horizon: int = 1,
      date_range: tuple[str, str] = None,
  ):
    """Creates a BQML ARIMA_PLUS_XREG model.

    Args:
        model_name: The name of the BQML model.
        time_series_timestamp_col: The name of the column containing timestamps.
        time_series_data_col: The name of the column containing the target
          metric.
        external_regressors: A list of column names to use as external
          regressors.
        time_series_id_col: (Optional) The name of the column identifying
          different time series.
        data_frequency: (Optional) The frequency of the data (e.g., "DAILY",
          "WEEKLY").
        holiday_region: (Optional) The region to consider for holidays.
        auto_arima: (Optional) Whether to enable auto ARIMA parameter tuning.
        horizon: (Optional) The number of points to forecast.
        date_range: (Optional) A tuple with the start and end date to train the
          model on. If None, the model will be trained on all data in the
          training table.

    Returns:
        The job object for the model creation query.
    """

    external_regressors_str = ", ".join(f"{col}" for col in external_regressors)
    time_series_id_col_option = (
        f"time_series_id_col = '{time_series_id_col}',"
        if time_series_id_col
        else ""
    )
    where_clause = ""
    if date_range:
      where_clause = f"""WHERE
                DATE({time_series_timestamp_col}) BETWEEN '{date_range[0]}' AND '{date_range[1]}'"""

    query = f"""
            CREATE OR REPLACE MODEL `{self.project_id}.{self.dataset_id}.{model_name}`
            OPTIONS (
                model_type = 'ARIMA_PLUS_XREG',
                time_series_timestamp_col = '{time_series_timestamp_col}',
                time_series_data_col = '{time_series_data_col}',
                {time_series_id_col_option}
                auto_arima = {str(auto_arima).upper()},
                data_frequency = '{data_frequency}',
                holiday_region = '{holiday_region}',
                horizon = {horizon}
            )
            AS
            SELECT
                {time_series_timestamp_col},
                {time_series_data_col},
                {time_series_id_col if time_series_id_col else ''},
                {external_regressors_str}
            FROM
                `{self.project_id}.{self.dataset_id}.{self.table_id}`
            {where_clause};
        """
    print(f"Query for creating the model : {query}")
    job = self.bq_client.query(query)
    result = job.result()
    output = result.to_dataframe()
    return output.to_dict()

  def check_if_model_exists(self, model_name: str):
    """Checks if a BQML ARIMA_PLUS_XREG model exists."""
    try:
      query = f"""
              SELECT
                  *
              FROM
                  `{self.project_id}.{self.dataset_id}.{model_name}`
              LIMIT 1;
          """
      job = self.bq_client.query(query)
      result = job.result()
      return True
    except Exception as e:
      print(f"Model {model_name} does not exist")
      return False

  def get_model_info(self, model_name: str):
    """Gets information about a BQML ARIMA_PLUS_XREG model."""
    query = f"""
            SELECT
                *
            FROM
                `{self.project_id}.{self.dataset_id}.model_description`
            WHERE
                model_name = '{model_name}'
            LIMIT 1;
        """
    job = self.bq_client.query(query)
    output = job.result()
    output_df = output.to_dataframe()
    return output_df.to_dict()

  def fetch_all_model_info(self):
    """Fetches all information about BQML ARIMA_PLUS_XREG models."""

    if not self.check_if_model_description_table_exists():
      self.create_model_description_table()

    query = f"""
            SELECT
                model_name, model_description
            FROM
                `{self.project_id}.{self.dataset_id}.model_description`;
        """
    job = self.bq_client.query(query)
    result = job.result()
    output = result.to_dataframe()
    print(f" All model info Result: {output}")
    return output.to_dict()

  def update_model_description(
      self,
      model_name: str,
      model_description: str,
      time_series_timestamp_col: str,
      time_series_data_col: str,
      external_regressors: str,
      time_series_id_col: str,
      data_frequency: str,
      holiday_region: str,
      auto_arima: str,
      horizon: str,
      date_range: str,
  ):
    """Updates the description of a BQML ARIMA_PLUS_XREG model."""
    query = f"""
            INSERT INTO `{self.project_id}.{self.dataset_id}.model_description`
            VALUES ('{model_name}', '{model_description}', '{time_series_timestamp_col}', '{time_series_data_col}', '{external_regressors}', '{time_series_id_col}', '{data_frequency}', '{holiday_region}', {str(auto_arima).upper()}, {horizon}, "{date_range}");
        """
    print(f"Query for updating the model description : {query}")
    job = self.bq_client.query(query)
    result = job.result()
    output = result.to_dataframe()
    return output.to_dict()

  def create_model_description_table(self):
    """Creates a table to store model descriptions."""
    job = self.bq_client.query(self.table_creation_query)
    result = job.result()
    output = result.to_dataframe()
    return output.to_dict()

  def check_if_model_description_table_exists(self):
    """Checks if the model description table exists."""
    try:
      query = f"""
              SELECT
                  *
              FROM
                  `{self.project_id}.{self.dataset_id}.model_description`
              LIMIT 1;
          """
      job = self.bq_client.query(query)
      result = job.result()
      return True
    except Exception as e:
      print(f"Model description table does not exist")
      return False

  def detect_anomalies(
      self,
      start_date: str,
      end_date: str,
      model_name: str,
      time_series_timestamp_col: str,
      time_series_data_col: str,
      anomaly_prob_threshold: float = 0.95,
      time_series_id_col: str = None,
      external_regressors: list[str] = None,
  ):
    """Detects anomalies in the time series data.

    Args:
        model_name: The name of the BQML model.
        anomaly_prob_threshold: The sensitivity threshold for anomaly detection.

    Returns:
        A pandas DataFrame with the anomaly detection results.
    """
    where_clause = ""
    if start_date and end_date:
      where_clause = f"""WHERE
                    DATE({time_series_timestamp_col}) BETWEEN DATE('{start_date}') AND DATE('{end_date}')"""

    # Build the SELECT clause dynamically to handle None values
    select_columns = []
    if time_series_timestamp_col:
      select_columns.append(time_series_timestamp_col)
    if time_series_data_col:
      select_columns.append(time_series_data_col)
    if time_series_id_col:
      select_columns.append(time_series_id_col)
    if external_regressors:
      select_columns.extend(external_regressors)
    select_clause = ", ".join(select_columns)

    query = f"""
            SELECT
                *
            FROM
                ML.DETECT_ANOMALIES(
                    MODEL `{self.project_id}.{self.dataset_id}.{model_name}`,
                    STRUCT({anomaly_prob_threshold} AS anomaly_prob_threshold)
                ,
            (
            SELECT
                {select_clause}
            FROM
                `{self.project_id}.{self.dataset_id}.{self.table_id}`
            {where_clause}
            )
            );
            """
    print(f"Query for detecting anomalies : {query}")
    job = self.bq_client.query(query)
    result = job.result()
    output = result.to_dataframe()
    return output.to_dict()

  def evaluate_model(self, model_name: str, evaluation_data_table: str = None):
    """Evaluates the BQML model.

    Args:
        model_name: The name of the BQML model.
        evaluation_data_table: (Optional) The name of the table with evaluation
          data. If None, evaluates the model with training data.

    Returns:
        A tuple containing two pandas DataFrames:
            - The `ML.ARIMA_EVALUATE` results.
            - The `ML.EVALUATE` results (if evaluation_data_table is provided).
            - The `ML.ARIMA_COEFFICIENTS` results.
    """

    arima_evaluate_query = f"""
            SELECT * FROM ML.ARIMA_EVALUATE(MODEL `{self.project_id}.{self.dataset_id}.{model_name}`);
        """
    arima_evaluate_job = self.bq_client.query(arima_evaluate_query)
    arima_evaluate_df = arima_evaluate_job.to_dataframe()

    arima_coefficients_query = f"""
            SELECT * FROM ML.ARIMA_COEFFICIENTS(MODEL `{self.project_id}.{self.dataset_id}.{model_name}`);
        """
    arima_coefficients_job = self.bq_client.query(arima_coefficients_query)
    arima_coefficients_df = arima_coefficients_job.to_dataframe()

    if evaluation_data_table:
      evaluate_query = f"""
              SELECT * FROM ML.EVALUATE (
                MODEL `{self.project_id}.{self.dataset_id}.{model_name}`,
                (
                  SELECT
                    *
                  FROM
                    `{self.project_id}.{self.dataset_id}.{evaluation_data_table}`
                )
              );
          """
      evaluate_job = self.bq_client.query(evaluate_query)
      evaluate_df = evaluate_job.to_dataframe()
      return arima_evaluate_df, evaluate_df, arima_coefficients_df
    else:
      return arima_evaluate_df, None, arima_coefficients_df


def create_bqml_arima_xreg_model(
    project_id: str,
    dataset_id: str,
    table_id: str,
    model_creation_config_dict: dict[str, Any],
):
  """Creates a BQML ARIMA_PLUS_XREG model."""
  bqml_arima_xreg = BQMLArimaXreg(project_id, dataset_id, table_id)
  print(f"Model creation config dict: {model_creation_config_dict}")
  model_creation_config = ModelCreationConfig.from_dict(
      model_creation_config_dict
  )
  if not bqml_arima_xreg.check_if_model_exists(
      model_creation_config.model_name
  ):
    print(
        f"Model {model_creation_config.model_name} does not exist. Creating"
        " model..."
    )
    bqml_arima_xreg.create_model(
        model_creation_config.model_name,
        model_creation_config.time_series_timestamp_col,
        model_creation_config.time_series_data_col,
        model_creation_config.external_regressors,
        model_creation_config.time_series_id_col,
        model_creation_config.data_frequency,
        model_creation_config.holiday_region,
        model_creation_config.auto_arima,
        model_creation_config.horizon,
        model_creation_config.date_range,
    )
    print(f"Model {model_creation_config.model_name} created.")
    print(
        f"Updating Model description: {model_creation_config.model_description}"
    )
    if bqml_arima_xreg.check_if_model_description_table_exists():
      print("Model description table exists.")
    else:
      print("Model description table does not exist. Creating table...")
      bqml_arima_xreg.create_model_description_table()
      print("Model description table created.")
    bqml_arima_xreg.update_model_description(
        model_creation_config.model_name,
        model_description=model_creation_config.model_description,
        time_series_timestamp_col=model_creation_config.time_series_timestamp_col,
        time_series_data_col=model_creation_config.time_series_data_col,
        external_regressors=", ".join(
            model_creation_config.external_regressors
        ),
        time_series_id_col=model_creation_config.time_series_id_col,
        data_frequency=model_creation_config.data_frequency,
        holiday_region=model_creation_config.holiday_region,
        auto_arima=model_creation_config.auto_arima,
        horizon=model_creation_config.horizon,
        date_range=str(model_creation_config.date_range)
        if model_creation_config.date_range
        else None,
    )
  else:
    print(f"Model {model_creation_config.model_name} already exists.")


def detect_anomalies(
    project_id: str,
    dataset_id: str,
    table_id: str,
    model_name: str,
    start_date: str,
    end_date: str,
    anomaly_prob_threshold: float = 0.95,
):
  """Detects anomalies in the time series data."""
  bqml_arima_xreg = BQMLArimaXreg(project_id, dataset_id, table_id)
  model_info = bqml_arima_xreg.get_model_info(model_name)
  print(f"Model Info fetched for detecting anomalies : {model_info}")
  return bqml_arima_xreg.detect_anomalies(
      start_date,
      end_date,
      model_name,
      model_info["time_series_timestamp_col"][0]
      if model_info["time_series_timestamp_col"][0]
      else None,
      model_info["time_series_data_col"][0]
      if model_info["time_series_data_col"][0]
      else None,
      anomaly_prob_threshold,
      model_info["time_series_id_col"][0]
      if model_info["time_series_id_col"][0]
      else None,
      model_info["external_regressors"][0].split(", ")
      if model_info["external_regressors"][0]
      else [],
  )


def check_if_model_exists(
    project_id: str,
    dataset_id: str,
    table_id: str,
    model_name: str,
):
  """Checks if a BQML ARIMA_PLUS_XREG model exists."""
  bqml_arima_xreg = BQMLArimaXreg(project_id, dataset_id, table_id)
  return bqml_arima_xreg.check_if_model_exists(model_name)


def get_model_info(
    project_id: str,
    dataset_id: str,
    table_id: str,
    model_name: str,
):
  """Gets information about a BQML ARIMA_PLUS_XREG model."""
  bqml_arima_xreg = BQMLArimaXreg(project_id, dataset_id, table_id)
  return bqml_arima_xreg.get_model_info(model_name)


def fetch_all_model_info(
    project_id: str,
    dataset_id: str,
    table_id: str,
):
  """Fetches all information about BQML ARIMA_PLUS_XREG models."""
  bqml_arima_xreg = BQMLArimaXreg(project_id, dataset_id, table_id)
  return bqml_arima_xreg.fetch_all_model_info()