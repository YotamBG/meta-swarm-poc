"""Minimal Swarm agent client."""

from __future__ import annotations

import logging
import os
import re
import uuid
from typing import Any, Dict, List, Optional

import requests


logger = logging.getLogger(__name__)


class SwarmAgent:
    """Simple agent that communicates with the meta-controller and tools."""

    def __init__(self) -> None:
        self.agent_id = os.getenv("AGENT_ID", f"agent-{uuid.uuid4().hex[:8]}")
        self.agent_name = os.getenv("AGENT_NAME", "meta-agent")
        self.agent_type = os.getenv("AGENT_TYPE", "general")
        self.system_prompt = os.getenv(
            "SYSTEM_PROMPT",
            "You are a helpful agent that orchestrates tool calls to solve tasks.",
        )
        self.meta_controller_url = os.getenv(
            "META_CONTROLLER_URL", "http://meta-controller:8000"
        )
        self.session = requests.Session()

        # External model configuration (optional)
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

        self.tools: Dict[str, Dict[str, Any]] = {}
        self.register_with_controller()
        self.refresh_tools()

    # ------------------------------------------------------------------
    # Registration helpers
    # ------------------------------------------------------------------
    def register_with_controller(self) -> None:
        """Register this agent with the meta-controller."""

        payload = {
            "id": self.agent_id,
            "name": self.agent_name,
            "type": self.agent_type,
            "system_prompt": self.system_prompt,
        }

        try:
            response = self.session.post(
                f"{self.meta_controller_url}/agents/register",
                json=payload,
                timeout=5,
            )
            response.raise_for_status()
            logger.info("Registered agent %s", self.agent_id)
        except requests.RequestException as exc:
            logger.warning("Failed to register agent: %s", exc)

    def refresh_tools(self) -> None:
        """Fetch available tools from the meta-controller."""

        try:
            response = self.session.get(
                f"{self.meta_controller_url}/tools", timeout=5
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict):
                tools_list = data.get("tools", [])
            else:
                tools_list = data

            self.tools = {
                tool["name"]: tool
                for tool in tools_list
                if isinstance(tool, dict) and "name" in tool
            }
            logger.info("Discovered tools: %s", list(self.tools))
        except requests.RequestException as exc:
            logger.warning("Failed to refresh tools: %s", exc)

    def list_agents(self) -> List[Dict[str, Any]]:
        """Return a list of registered agents from the meta-controller."""

        try:
            response = self.session.get(
                f"{self.meta_controller_url}/agents", timeout=5
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict):
                return data.get("agents", [])
            return data
        except requests.RequestException as exc:
            logger.warning("Failed to list agents: %s", exc)
            return []

    # ------------------------------------------------------------------
    # Task execution
    # ------------------------------------------------------------------
    def run(self, task: str) -> Dict[str, Any]:
        """Execute a task, optionally delegating to a tool."""

        logger.info("Running task: %s", task)
        tool_request = self._maybe_build_calculator_request(task)

        if tool_request is not None:
            logger.info("Delegating to tool: %s", tool_request["tool"])
            return self.use_tool(tool_request["tool"], tool_request["input"])

        # Fallback to a simple LLM-like response (no external call for simplicity)
        if self.gemini_api_key:
            return {
                "agent_id": self.agent_id,
                "message": (
                    "[Gemini simulated] I would use the Gemini model to reply, "
                    "but this environment returns a stub response."
                ),
            }

        return {
            "agent_id": self.agent_id,
            "message": f"I received the task '{task}' and no tool was required.",
        }

    @staticmethod
    def _maybe_build_calculator_request(task: str) -> Optional[Dict[str, Any]]:
        """Extract a simple arithmetic intent from a task string."""

        match = re.search(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)", task)
        if not match:
            return None

        x, operator, y = match.groups()
        operation_map = {
            "+": "add",
            "-": "subtract",
            "*": "multiply",
            "/": "divide",
        }

        return {
            "tool": "calculator",
            "input": {
                "operation": operation_map.get(operator),
                "x": float(x),
                "y": float(y),
            },
        }

    def use_tool(self, tool_name: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke a tool via the meta-controller."""

        if tool_name not in self.tools:
            self.refresh_tools()
        if tool_name not in self.tools:
            raise ValueError(f"Tool '{tool_name}' is not registered")

        try:
            response = self.session.post(
                f"{self.meta_controller_url}/tools/{tool_name}/execute",
                json=input_data,
                timeout=10,
            )
            response.raise_for_status()
            result = response.json()
            return {
                "agent_id": self.agent_id,
                "tool": tool_name,
                "result": result,
            }
        except requests.RequestException as exc:
            logger.error("Tool execution failed: %s", exc)
            raise


_singleton_agent: Optional[SwarmAgent] = None


def get_agent() -> SwarmAgent:
    """Return a singleton agent instance for the FastAPI app."""

    global _singleton_agent
    if _singleton_agent is None:
        logging.basicConfig(level=logging.INFO)
        _singleton_agent = SwarmAgent()
    return _singleton_agent
