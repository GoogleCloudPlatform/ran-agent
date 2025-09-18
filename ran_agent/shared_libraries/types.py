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

"""This module defines common data schemas and types used across the RAN AI agents.

It includes Pydantic models for representing anomalies, summaries, and
configurations for creating BigQuery ML models. These types ensure consistent
data structures and validation throughout the agent system.
"""

from typing import Any

from google.genai import types
import pydantic
import json


Field = pydantic.Field
BaseModel = pydantic.BaseModel
agent_config = types.GenerateContentConfig(
    temperature=0.2,
)


class AnomalieList(BaseModel):
  """Anomalies."""
  anomalies: list[str]


class Anomalie(BaseModel):
  """Anomaly."""
  metric_name: str
  start_time: str
  end_time: str
  impact: str
  severity: str
  expected_value: str
  actual_value: str
  affected_ran_entities: str
  potential_contributing_factors: str


class Summary(BaseModel):
  """Summary."""
  summary: str
  explanation: str
  anomalies: AnomalieList
  no_anomalies: bool
  error: bool
  error_message: str


class SummaryList(BaseModel):
  """SummaryList."""
  summaries: list[Summary]


class ModelCreationConfig:
  """Configuration for creating a time series model."""
  model_name: str
  time_series_timestamp_col: str
  time_series_data_col: str
  external_regressors: list[str]
  time_series_id_col: str = ''
  data_frequency: str = 'AUTO_FREQUENCY'
  holiday_region: str = 'US'
  auto_arima: bool = True
  horizon: int = 1
  date_range: tuple[str, str] = None
  model_description: str = 'None'

  def __init__(
      self,
      model_name: str,
      time_series_timestamp_col: str,
      time_series_data_col: str,
      external_regressors: list[str],
      time_series_id_col: str = '',
      data_frequency: str = 'AUTO_FREQUENCY',
      holiday_region: str = 'US',
      auto_arima: bool = True,
      horizon: int = 1,
      date_range: tuple[str, str] = None,
      model_description: str = 'None',
  ):
    self.model_name = model_name
    self.time_series_timestamp_col = time_series_timestamp_col
    self.time_series_data_col = time_series_data_col
    self.external_regressors = external_regressors
    self.time_series_id_col = time_series_id_col
    self.data_frequency = data_frequency
    self.holiday_region = holiday_region
    self.auto_arima = auto_arima
    self.horizon = horizon
    self.date_range = date_range
    self.model_description = model_description

  @staticmethod
  def from_json(data_str: str):
    """Create a ModelCreationConfig from a json object.

    Args:
        data_str: json string.
    """
    data = json.loads(data_str)
    return ModelCreationConfig(
        model_name=data['model_name'],
        time_series_timestamp_col=data['time_series_timestamp_col'],
        time_series_data_col=data['time_series_data_col'],
        external_regressors=data['external_regressors'],
        time_series_id_col=data.get('time_series_id_col', ''),
        data_frequency=data.get('data_frequency', 'AUTO_FREQUENCY'),
        holiday_region=data.get('holiday_region', 'US'),
        auto_arima=data.get('auto_arima', True),
        horizon=data.get('horizon', 1),
        date_range=data.get('date_range'),
        model_description=data.get('model_description', 'None'),
    )

  @staticmethod
  def from_dict(data_dict: dict[str, Any]):
    """Create a ModelCreationConfig from a dict object."""
    return ModelCreationConfig(
        model_name=data_dict['model_name'],
        time_series_timestamp_col=data_dict['time_series_timestamp_col'],
        time_series_data_col=data_dict['time_series_data_col'],
        external_regressors=data_dict['external_regressors'],
        time_series_id_col=data_dict.get('time_series_id_col', ''),
        data_frequency=data_dict.get('data_frequency', 'AUTO_FREQUENCY'),
        holiday_region=data_dict.get('holiday_region', 'US'),
        auto_arima=data_dict.get('auto_arima', True),
        horizon=data_dict.get('horizon', 1),
        date_range=data_dict.get('date_range'),
        model_description=data_dict.get('model_description', 'None'),
    )
