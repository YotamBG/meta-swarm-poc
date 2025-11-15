"""Minimal meta-controller for the swarm."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent_registry import AgentRegistry
from tool_registry import ToolRegistry


logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Meta Controller")
agents = AgentRegistry()
tools = ToolRegistry()


class AgentRegistration(BaseModel):
    id: str
    name: str
    type: str = "general"
    system_prompt: str | None = None


class ToolRegistration(BaseModel):
    name: str
    endpoint: str
    description: str | None = None
    metadata: Dict[str, Any] | None = None


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/agents/register")
async def register_agent(agent: AgentRegistration) -> Dict[str, Any]:
    agents.register(agent.id, agent.dict())
    return {"success": True, "agent": agent}


@app.get("/agents")
async def list_agents() -> Dict[str, Any]:
    return {"agents": agents.list_all()}


@app.post("/tools/register")
async def register_tool(tool: ToolRegistration) -> Dict[str, Any]:
    tools.register(tool.name, tool.dict())
    logger.info("Registered tool %s at %s", tool.name, tool.endpoint)
    return {"success": True, "tool": tool}


@app.get("/tools")
async def list_tools() -> Dict[str, Any]:
    return {"tools": tools.list_all()}


@app.post("/tools/{tool_name}/execute")
async def execute_tool(tool_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    tool = tools.get(tool_name)
    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")

    try:
        response = requests.post(tool["endpoint"], json=payload, timeout=10)
        response.raise_for_status()
        return {"tool": tool_name, "result": response.json()}
    except requests.RequestException as exc:
        logger.error("Failed to execute tool %s: %s", tool_name, exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
