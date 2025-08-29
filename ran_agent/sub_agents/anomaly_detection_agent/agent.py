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

"""Agent for anomaly detection."""

from google.adk.agents import Agent
from google.adk.tools import agent_tool
from ran_agent.shared_libraries.types import agent_config
from ran_agent.tools.bqml_training import check_if_model_exists
from ran_agent.tools.bqml_training import create_bqml_arima_xreg_model
from ran_agent.tools.bqml_training import detect_anomalies
from ran_agent.tools.bqml_training import fetch_all_model_info
from ran_agent.tools.bqml_training import get_model_info
from ran_agent.tools.memory import _load_metadata
from ran_agent.tools.memory import get_model_id
from ran_agent.tools.memory import memorize
from ran_agent.tools.memory import memorize_json

from . import prompt

from google.adk.tools.agent_tool import AgentTool

AgentTool = agent_tool.AgentTool

data_collection_agent = Agent(
    model=get_model_id(),
    name="data_collection_agent",
    description="Collects data for model training and validation",
    instruction=prompt.DATA_COLLECTION_AGENT_INSTR,
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    tools=[
        memorize_json,
    ],
)

model_training_agent = Agent(
    model=get_model_id(),
    name="model_training_agent",
    description="handles queries only related to model training",
    instruction=prompt.MODEL_TRAINING_AGENT_INSTR,
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    tools=[
        create_bqml_arima_xreg_model,
    ],
)


anomaly_detection_agent = Agent(
    model=get_model_id(),
    name="anomaly_detection_agent",
    description="handles queries related to anomaly detection",
    instruction=prompt.ANOMALY_DETECTION_AGENT_INSTR,
    before_agent_callback=_load_metadata,
    generate_content_config=agent_config,
    tools=[
        AgentTool(agent=model_training_agent),
        AgentTool(agent=data_collection_agent),
        memorize,
        detect_anomalies,
        check_if_model_exists,
        get_model_info,
        fetch_all_model_info,
        detect_anomalies,

    ],
)