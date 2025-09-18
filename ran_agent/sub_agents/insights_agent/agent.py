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


"""This module defines the `insights_agent` and its sub-agents.

The `insights_agent` is responsible for extracting and presenting data insights
from RAN datasets. It utilizes the `nl2sql_agent` to convert natural language
queries into executable BigQuery SQL, which is then used to retrieve and
analyze the data.
"""


from google.adk.agents import Agent
from google.adk.tools import agent_tool
from ran_agent.shared_libraries.types import agent_config
from ran_agent.tools.bq_utils import bigquery_get_table_schema
from ran_agent.tools.bq_utils import bigquery_query_data
from ran_agent.tools.memory import _load_metadata
from ran_agent.tools.memory import get_model_id
from ran_agent.tools.memory import memorize
from . import prompt


AgentTool = agent_tool.AgentTool
nl2sql_agent = Agent(
    model=get_model_id(),
    name="nl2sql_agent",
    description=(
        "This agent is responsible for converting natural language queries into"
        " SQL queries suitable for BigQuery. It leverages the BigQuery schema"
        " to generate accurate and efficient SQL."
    ),
    instruction=prompt.NL2SQL_AGENT_INSTR,
    generate_content_config=agent_config,
    tools=[bigquery_get_table_schema],
)

insights_agent = Agent(
    model=get_model_id(),
    name="insights_agent",
    description=(
        "This agent specializes in handling user queries that require"
        " extracting data insights from RAN data. It uses the nl2sql_agent to"
        " convert natural language into SQL and then queries BigQuery to fetch"
        " the data."
    ),
    instruction=prompt.INIGHTS_AGENT_INSTR,
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    tools=[AgentTool(agent=nl2sql_agent), memorize, bigquery_query_data],
)
