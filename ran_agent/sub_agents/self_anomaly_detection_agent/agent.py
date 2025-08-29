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

"""Agent definition for self anomaly detection."""

from google.adk.agents import Agent
from google.adk.tools import agent_tool
from ran_agent.shared_libraries.types import agent_config
from ran_agent.tools.bq_utils import bigquery_query_data
from ran_agent.tools.memory import _load_metadata
from ran_agent.tools.memory import get_model_id
from ran_agent.tools.memory import memorize
from . import prompt


AgentTool = agent_tool.AgentTool
nl2sql_agent = Agent(
    model=get_model_id(),
    name="nl2sql_agent",
    description="An nl2sql agent",
    instruction=prompt.NL2SQL_AGENT_INSTR,
    generate_content_config=agent_config,
    tools=[
        bigquery_query_data,
    ],
)

self_anomaly_detection_agent = Agent(
    model=get_model_id(),
    name="self_anomaly_detection_agent",
    description=(
        "Handles all anomaly detection, pattern detection and baseline"
        " detection queries"
    ),
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    instruction=prompt.SELF_ANOMALY_DETECTION_AGENT_INSTR,
    tools=[
        memorize,
        AgentTool(agent=nl2sql_agent),
    ],
)
