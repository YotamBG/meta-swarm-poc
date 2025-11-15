"""Simple calculator tool service."""

from __future__ import annotations

import logging
import os
import time
from typing import Dict

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Calculator Tool")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CalculationRequest(BaseModel):
    operation: str
    x: float
    y: float


def register_tool_with_controller() -> None:
    meta_controller_url = os.getenv("META_CONTROLLER_URL", "http://meta-controller:8000")
    tool_name = os.getenv("TOOL_NAME", "calculator")
    endpoint = os.getenv("TOOL_ENDPOINT", "http://calculator:8000/calculate")

    payload: Dict[str, object] = {
        "name": tool_name,
        "endpoint": endpoint,
        "description": "Basic arithmetic operations",
        "metadata": {"language": "python", "category": "math"},
    }

    for attempt in range(5):
        try:
            response = requests.post(
                f"{meta_controller_url}/tools/register", json=payload, timeout=5
            )
            response.raise_for_status()
            logger.info("Registered tool '%s' with meta-controller", tool_name)
            return
        except requests.RequestException as exc:
            wait_seconds = 2 ** attempt / 2
            logger.warning(
                "Failed to register tool (attempt %s/5): %s", attempt + 1, exc
            )
            time.sleep(wait_seconds)
    logger.error("Unable to register tool '%s' after retries", tool_name)


@app.on_event("startup")
def on_startup() -> None:  # pragma: no cover - startup side-effect
    register_tool_with_controller()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/calculate")
def calculate(request: CalculationRequest) -> dict:
    op = request.operation.lower()

    if op == "add":
        result = request.x + request.y
    elif op == "subtract":
        result = request.x - request.y
    elif op == "multiply":
        result = request.x * request.y
    elif op == "divide":
        if request.y == 0:
            raise HTTPException(status_code=400, detail="Cannot divide by zero")
        result = request.x / request.y
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported operation '{request.operation}'")

    return {"operation": op, "x": request.x, "y": request.y, "result": result}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
