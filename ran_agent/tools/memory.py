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

"""The 'memorize' tool for several agents to affect session states."""

from datetime import datetime
import json
import json
import os
from typing import Any, Dict

from google.adk.agents.callback_context import CallbackContext
from google.adk.sessions.state import State
from google.adk.tools import ToolContext
from google.genai import types
from ran_agent.shared_libraries import constants
from ran_agent.tools.bq_utils import bigquery_get_all_table_schemas_in_dataset
from ran_agent.tools.bq_utils import bigquery_get_table_schema
from ran_agent.tools.bq_utils import bigquery_query_data

VARIABLES_PATH = os.path.join(
    os.path.dirname(__file__), '../profiles/variables.json'
)


def memorize_list(key: str, value: str, tool_context: ToolContext):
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
  print(f'Stored num of items under "{key}": "{len(value)}"')
  return {'status': f'Stored "{key}": "{value}"'}


def memorize_json(key: str, value: dict, tool_context: ToolContext):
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
  print(
      f'Stored no of keys under "{key}":'
      f' {len(updates) if updates else "no changes"}'
  )
  return {
      'status': (
          f'Stored no of keys under "{key}":'
          f' {len(updates) if updates else "no changes"}'
      )
  }


def memorize(key: str, value: str, tool_context: ToolContext):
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
  print(f'Stored "{key}": "{value}"')
  return {'status': f'Stored "{key}": "{value}"'}


def forget(key: str, value: str, tool_context: ToolContext):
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


def _set_initial_states(source: Dict[str, Any], target: State):
  """Setting the initial session state given a JSON object of states.

  Args:
      source: A JSON object of states.
      target: The session state object to insert into.
  """
  if constants.SYSTEM_TIME not in target:
    target[constants.SYSTEM_TIME] = str(datetime.now())

  if constants.BQ_INITIALIZED not in target:
    target[constants.BQ_INITIALIZED] = True
    target.update(source)
  if constants.BQ_DATA not in target:
    target[constants.BQ_DATA] = None
  if constants.KPI_DICT not in target:
    target[constants.KPI_DICT] = None
  if constants.USE_CASE not in target:
    target[constants.USE_CASE] = None


def _load_starting_state(callback_context: CallbackContext):
  """Load starting state from memory."""
  if constants.BQ_INITIALIZED in callback_context.state:
    return
  data = {}
  with open(VARIABLES_PATH, 'r') as file:
    data = json.load(file)
  _set_initial_states(data['state'], callback_context.state)


def _load_metadata(callback_context: CallbackContext):
  """Load metadata from memory."""
  _load_bigquery_schema(callback_context)


def _load_bigquery_schema(callback_context: CallbackContext):
  """Load starting state from memory."""
  if constants.BQ_SCHEMA in callback_context.state:
    return
  project_id = callback_context.state['GCP_PROJECT_ID']
  dataset_id = callback_context.state['BQ_DATASET_ID']
  table_id = callback_context.state['BQ_RAN_TABLE_ID']
  schema = json.loads(
      bigquery_get_table_schema(project_id, dataset_id, table_id)
  )
  table_id = callback_context.state['BQ_COUNTER_DESCRIPTIONS_TABLE_ID']
  query = f'SELECT * FROM {dataset_id}.{table_id}'
  data = json.loads(bigquery_query_data(project_id, query))
  descriptions = {
      item['string_field_0']: item['string_field_1'] for item in data
  }
  for column in schema:
    column['description'] = descriptions.get(column['name'].upper(), '')
  memorize_list(constants.BQ_SCHEMA, schema, callback_context)


def get_kpis(callback_context: CallbackContext):
  """Returns a dictionary of KPIs for a given use case.

  Args:
    callback_context: The callback context.

  Returns:
    A dictionary of KPIs.
  """
  kpi_dict = {}
  current_state = callback_context.state.to_dict()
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
    memorize_json(constants.KPI_DICT, kpi_dict, callback_context)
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


def get_model_id():
  with open(VARIABLES_PATH, 'r') as file:
    data = json.load(file)
  return data['model_id']