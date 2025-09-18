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

"""This module provides tools for managing session memory within the RAN AI agents.

The core functionality includes `memorize`, `memorize_list`, and `memorize_json`
for storing various types of information in the agent's session state. It also
includes `forget` for removing stored information.

Additionally, this module handles loading initial states and metadata, such as
BigQuery schema, into the session state upon agent initialization.
"""


import datetime
import json
import os
from typing import Any
from absl import logging

from google.adk import tools
from google.adk.agents import callback_context
from google.adk.sessions import state
from google.genai import types
from ran_agent.shared_libraries import constants
from ran_agent.tools.bq_utils import bigquery_get_table_schema
from ran_agent.tools.bq_utils import bigquery_query_data


ToolContext = tools.ToolContext
State = state.State
CallbackContext = callback_context.CallbackContext

VARIABLES_PATH = os.path.join(
    os.path.dirname(__file__), '../profiles/variables.json'
)


def memorize_list(
    key: str, value: str, tool_context: ToolContext
) -> dict[str, str]:
  """Memorize pieces of information.

  Args:
      key: the label indexing the memory to store the value.
      value: the information to be stored.
      tool_context: The ADK tool context.

  Returns:
      A status message.
  """
  mem_dict = tool_context.state
  if key not in mem_dict:
    mem_dict[key] = []
  if value not in mem_dict[key]:
    mem_dict[key].append(value)
  logging.info('Stored num of items under "%s": "%s"', key, len(value))
  return {'status': f'Stored "{key}": "{value}"'}


def memorize_json(
    key: str, value: dict[str, Any], tool_context: ToolContext
) -> dict[str, str]:
  """Memorize key-value pairs from a JSON object under a top-level key.

  Args:
      key: The main key to group the stored JSON entries under.
      value: The dictionary of key-value pairs to store.
      tool_context: The ADK tool context.

  Returns:
      A status message.
  """
  mem_dict = tool_context.state

  if key not in mem_dict or not isinstance(mem_dict[key], dict):
    mem_dict[key] = {}

  updates = []
  for k, v in value.items():
    if mem_dict[key].get(k) != v:
      mem_dict[key][k] = v
      updates.append(k)
  logging.info(
      'Stored no of keys under "%s": %s',
      key,
      len(updates) if updates else 'no changes',
  )
  return {
      'status': (
          f'Stored no of keys under "{key}":'
          f' {len(updates) if updates else "no changes"}'
      )
  }


def memorize(key: str, value: str, tool_context: ToolContext) -> dict[str, str]:
  """Memorize pieces of information, one key-value pair at a time.

  Args:
      key: the label indexing the memory to store the value.
      value: the information to be stored.
      tool_context: The ADK tool context.

  Returns:
      A status message.
  """
  mem_dict = tool_context.state
  mem_dict[key] = value
  logging.info('Stored "%s": "%s"', key, value)
  return {'status': f'Stored "{key}": "{value}"'}


def forget(key: str, value: str, tool_context: ToolContext) -> dict[str, str]:
  """Forget pieces of information.

  Args:
      key: the label indexing the memory to store the value.
      value: the information to be removed.
      tool_context: The ADK tool context.

  Returns:
      A status message.
  """
  if tool_context.state[key] is None:
    tool_context.state[key] = []
  if value in tool_context.state[key]:
    tool_context.state[key].remove(value)
  return {'status': f'Removed "{key}": "{value}"'}


def _set_initial_states(source: dict[str, Any], target: State) -> None:
  """Setting the initial session state given a JSON object of states.

  Args:
      source: A JSON object of states.
      target: The session state object to insert into.
  """
  if constants.SYSTEM_TIME not in target:
    target[constants.SYSTEM_TIME] = str(datetime.datetime.now())

  if constants.BQ_INITIALIZED not in target:
    target[constants.BQ_INITIALIZED] = True
    target.update(source)
  if constants.BQ_DATA not in target:
    target[constants.BQ_DATA] = None
  if constants.KPI_DICT not in target:
    target[constants.KPI_DICT] = None
  if constants.USE_CASE not in target:
    target[constants.USE_CASE] = None


def _load_starting_state(current_callback_context: CallbackContext) -> None:
  """Load starting state from memory.

  Args:
    current_callback_context: The callback context.
  """
  if constants.BQ_INITIALIZED in current_callback_context.state:
    return
  with open(VARIABLES_PATH, 'r') as file:
    data = json.load(file)
  _set_initial_states(data['state'], current_callback_context.state)


def load_starting_state(current_callback_context: CallbackContext) -> None:
  """Load starting state from memory.

  This function is used to load the starting state from memory. It is
  different from _load_starting_state in that it is not a private method.
  This allows it to be called from the root agent.

  Args:
    current_callback_context: The callback context.
  """
  _load_starting_state(current_callback_context)


def _load_metadata(current_callback_context: CallbackContext) -> None:
  """Load metadata from memory.

  Args:
    current_callback_context: The callback context.
  """
  _load_bigquery_schema(current_callback_context)


def load_metadata(current_callback_context: CallbackContext) -> None:
  """Load metadata from memory.

  This function is used to load the metadata from memory. It is
  different from _load_metadata in that it is not a private method.
  This allows it to be called from the root agent.

  Args:
    current_callback_context: The callback context.
  """
  _load_metadata(current_callback_context)


def _load_bigquery_schema(current_callback_context: CallbackContext):
  """Load starting state from memory.

  Args:
    current_callback_context: The callback context.
  """
  if constants.BQ_SCHEMA in current_callback_context.state:
    return
  project_id = current_callback_context.state['GCP_PROJECT_ID']
  dataset_id = current_callback_context.state['BQ_DATASET_ID']
  table_id = current_callback_context.state['BQ_RAN_TABLE_ID']
  schema = json.loads(
      bigquery_get_table_schema(project_id, dataset_id, table_id)
  )
  table_id = current_callback_context.state['BQ_COUNTER_DESCRIPTIONS_TABLE_ID']
  query = f'SELECT * FROM {dataset_id}.{table_id}'
  data = json.loads(bigquery_query_data(project_id, query))
  descriptions = {
      item['string_field_0']: item['string_field_1'] for item in data
  }
  for column in schema:
    column['description'] = descriptions.get(column['name'].upper(), '')
  memorize_list(constants.BQ_SCHEMA, schema, callback_context)


def load_bigquery_schema(current_callback_context: CallbackContext):
  """Load bigquery schema from memory.

  This function is used to load the bigquery schema from memory. It is
  different from _load_bigquery_schema in that it is not a private method.
  This allows it to be called from the root agent.

  Args:
    current_callback_context: The callback context.
  """
  _load_bigquery_schema(current_callback_context)


def get_kpis(current_callback_context: CallbackContext) -> types.Content | None:
  """Returns a dictionary of KPIs for a given use case.

  Args:
    current_callback_context: The callback context.

  Returns:
    A dictionary of KPIs.
  """
  kpi_dict = {}
  current_state = current_callback_context.state.to_dict()
  if current_state.get('use_case', None) == 'congestion':
    kpi_dict['Eucell UL Throughput [kbps]'] = (
        'pmuethpvolul / (pmUeThpTimeUl/1000)'
    )
    kpi_dict['Eucell DL Throughput [kbps]'] = (
        'pmuethpvolul / (pmUeThpTimeDl/1000)'
    )
    kpi_dict['Eucell Throughput [kbps]'] = (
        'pmuethpvolul / (pmUeThpTimeUl/1000 + pmUeThpTimeDl/1000)'
    )
    memorize_json(constants.KPI_DICT, kpi_dict, current_callback_context)
    return types.Content(
        parts=[
            types.Part(
                text=(
                    'Agent Recommend KPI Agent skipped by before_agent_callback'
                )
            )
        ],
        role='model',  # Assign model role to the overriding response
    )
  else:
    return None


def get_model_id() -> str:
  with open(VARIABLES_PATH, 'r') as file:
    data = json.load(file)
  return data['model_id']
