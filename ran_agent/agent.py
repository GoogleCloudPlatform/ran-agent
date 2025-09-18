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


"""This module defines and configures the root agent for the RAN AI assistant.

The root agent is the entry point for all user interactions, orchestrating
the various sub-agents to handle different types of queries related to RAN data
insights, anomaly detection, and use case analysis. It loads necessary metadata
and initial states before delegating tasks to specialized sub-agents.

"""

from google.adk.agents import Agent
from google.adk.tools import agent_tool

from . import prompt
from .sub_agents.insights_agent.agent import insights_agent
from .sub_agents.anomaly_detection_agent.agent import anomaly_detection_agent
from .sub_agents.usecase_agent.agent import usecase_agent
from .tools.memory import _load_metadata
from .tools.memory import _load_starting_state
from .tools.memory import get_model_id

AgentTool = agent_tool.AgentTool
root_agent = Agent(
    model=get_model_id(),
    name="root_agent",
    description=(
        "The root agent for the RAN AI assistant. It is responsible for"
        " receiving all top-level user queries, classifying their intent, and"
        " delegating them to the appropriate sub-agents for further processing."
        " This agent acts as the primary orchestrator of the RAN AI system."
    ),
    instruction=prompt.ROOT_AGENT_INSTR,
    sub_agents=[
        insights_agent,
        usecase_agent,
        anomaly_detection_agent,
    ],
    before_agent_callback=[_load_starting_state, _load_metadata],
)
