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

"""Agent for handling use case related queries."""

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
    description="A recommend KPI agent",
    instruction=prompt.RECOMMEND_KPI_AGENT_INSTR,
    generate_content_config=agent_config,
    before_agent_callback=get_kpis
)

nl2sql_agent = Agent(
    model=get_model_id(),
    name="nl2sql_agent",
    description="A nl2sql agent",
    instruction=prompt.NL2SQL_AGENT_INSTR,
    generate_content_config=agent_config,
    tools=[
        bigquery_query_data,
    ],
)

usecase_agent = Agent(
    model=get_model_id(),
    name="usecase_agent",
    description="handles queries related to usecases",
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
