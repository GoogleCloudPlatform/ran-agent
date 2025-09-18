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

"""This module defines the `usecase_agent` and its sub-agents.

The `usecase_agent` is designed to address specific RAN network analysis
scenarios (e.g., congestion, handover). It leverages the `recommend_kpi_agent`
to identify relevant KPIs and the `nl2sql_agent` to convert natural language
queries into BigQuery SQL, fetching the necessary data for analysis.
"""

from google.adk.agents import Agent
from google.adk.tools import agent_tool
from ran_agent.shared_libraries.types import agent_config
from ran_agent.tools.bq_utils import bigquery_query_data
from ran_agent.tools.bq_utils import query_counters
from ran_agent.tools.bq_utils import query_KPIs
from ran_agent.tools.memory import _load_metadata
from ran_agent.tools.memory import get_kpis
from ran_agent.tools.memory import get_model_id
from ran_agent.tools.memory import memorize
from ran_agent.tools.memory import memorize_list
from . import prompt


AgentTool = agent_tool.AgentTool


recommend_kpi_agent = Agent(
    model=get_model_id(),
    name="recommend_kpi_agent",
    description=(
        "This agent recommends Key Performance Indicators (KPIs) relevant to a"
        " specific use case. It is invoked before the usecase_agent to ensure"
        " the appropriate KPIs are considered for the analysis."
    ),
    instruction=prompt.RECOMMEND_KPI_AGENT_INSTR,
    generate_content_config=agent_config,
    before_agent_callback=get_kpis,
)

nl2sql_agent = Agent(
    model=get_model_id(),
    name="nl2sql_agent",
    description=(
        "This agent translates natural language queries into SQL queries for"
        " BigQuery, enabling data retrieval for various use cases handled by"
        " the usecase_agent."
    ),
    instruction=prompt.NL2SQL_AGENT_INSTR,
    generate_content_config=agent_config,
    tools=[
        bigquery_query_data,
    ],
)

usecase_agent = Agent(
    model=get_model_id(),
    name="usecase_agent",
    description=(
        "This agent is responsible for handling queries related to specific RAN"
        " use cases, such as congestion analysis, handover performance, and"
        " call completion rates. It utilizes the recommend_kpi_agent and"
        " nl2sql_agent to gather necessary data and insights."
    ),
    instruction=prompt.USECASE_AGENT_INSTR,
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    tools=[
        AgentTool(agent=recommend_kpi_agent),
        AgentTool(agent=nl2sql_agent),
        memorize,
        memorize_list,
    ],
)
