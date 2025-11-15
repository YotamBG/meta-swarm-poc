"""Minimal FastAPI surface for the swarm agent."""

import logging
from typing import Dict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent import get_agent


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Swarm Agent API")


class Query(BaseModel):
    task: str


class ToolRequest(BaseModel):
    tool_name: str
    input_data: Dict[str, object]


@app.get("/health")
def health() -> Dict[str, str]:
    agent = get_agent()
    return {"status": "ok", "agent_id": agent.agent_id}


@app.get("/info")
def info() -> Dict[str, object]:
    agent = get_agent()
    return {
        "agent_id": agent.agent_id,
        "type": agent.agent_type,
        "system_prompt": agent.system_prompt,
        "tools": list(agent.tools.keys()),
        "other_agents": agent.list_agents(),
    }


@app.post("/ask")
def ask(query: Query) -> Dict[str, object]:
    agent = get_agent()
    try:
        result = agent.run(query.task)
        return {
            "agent_id": agent.agent_id,
            "response": result,
        }
    except Exception as exc:  # pragma: no cover - surface errors cleanly
        logger.exception("Agent execution failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/use-tool")
def use_tool(request: ToolRequest) -> Dict[str, object]:
    agent = get_agent()
    try:
        return agent.use_tool(request.tool_name, request.input_data)
    except Exception as exc:  # pragma: no cover
        logger.exception("Tool execution failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
