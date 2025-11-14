"""
Agent API with LangSmith Tracing
"""
import os
import json
import logging
from datetime import datetime
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from agent import get_agent
from typing import Optional, Dict, Any

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
META_CONTROLLER_URL = os.getenv("META_CONTROLLER_URL", "http://localhost:5000")
LANGCHAIN_ENDPOINT = os.getenv("LANGCHAIN_ENDPOINT", "http://localhost:1984")
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY", "local_key")
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "meta-foodie-swarm")

# Initialize LangSmith client
try:
    from langsmith import Client
    from langsmith.schemas import Run, Example
    
    client = Client(
        api_url=LANGCHAIN_ENDPOINT,
        api_key=LANGCHAIN_API_KEY
    )
    logger.info(f"Connected to LangSmith at {LANGCHAIN_ENDPOINT}")
    
    # Create project if it doesn't exist
    try:
        client.read_project(project_name=LANGCHAIN_PROJECT)
    except:
        client.create_project(LANGCHAIN_PROJECT)
        logger.info(f"Created new LangSmith project: {LANGCHAIN_PROJECT}")
        
except Exception as e:
    logger.warning(f"Failed to initialize LangSmith: {e}")
    client = None

# Initialize FastAPI
app = FastAPI(title="Agent API with LangSmith Tracing")

app = FastAPI(title="Agent API with LangSmith Tracing")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store active runs
active_runs = {}

# Add middleware for request tracing
@app.middleware("http")
async def add_tracing(request: Request, call_next):
    # Add correlation ID to track requests across services
    correlation_id = request.headers.get("x-correlation-id", "") or f"gen-{os.urandom(8).hex()}"
    
    # Log the start of the request
    start_time = datetime.utcnow()
    request_metadata = {
        "method": request.method,
        "url": str(request.url),
        "headers": {k: v for k, v in request.headers.items() if k.lower() not in ['authorization', 'cookie']},
        "correlation_id": correlation_id,
        "start_time": start_time.isoformat()
    }
    
    logger.info(f"Request started: {json.dumps(request_metadata, indent=2)}")
    
    try:
        # Process the request
        response = await call_next(request)
        
        # Log successful completion
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        response_metadata = {
            **request_metadata,
            "status_code": response.status_code,
            "end_time": end_time.isoformat(),
            "duration_seconds": duration
        }
        
        logger.info(f"Request completed: {json.dumps(response_metadata, indent=2)}")
        
        # Log to LangSmith if available
        if client is not None:
            try:
                client.create_run(
                    name=f"{request.method} {request.url.path}",
                    run_type="chain",
                    inputs={
                        "method": request.method,
                        "url": str(request.url),
                        "headers": request_metadata["headers"],
                        "correlation_id": correlation_id
                    },
                    outputs={"status_code": response.status_code},
                    start_time=start_time.timestamp(),
                    end_time=end_time.timestamp(),
                )
            except Exception as e:
                logger.error(f"Failed to log to LangSmith: {e}")
        
        return response
        
    except Exception as e:
        # Log error
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        error_metadata = {
            **request_metadata,
            "error": str(e),
            "error_type": type(e).__name__,
            "end_time": end_time.isoformat(),
            "duration_seconds": duration
        }
        
        logger.error(f"Request failed: {json.dumps(error_metadata, indent=2)}")
        
        # Log error to LangSmith if available
        if client is not None:
            try:
                client.create_run(
                    name=f"{request.method} {request.url.path}",
                    run_type="chain",
                    inputs={
                        "method": request.method,
                        "url": str(request.url),
                        "headers": request_metadata["headers"],
                        "correlation_id": correlation_id
                    },
                    error={"error": str(e), "type": type(e).__name__},
                    start_time=start_time.timestamp(),
                    end_time=end_time.timestamp(),
                )
            except Exception as langsmith_error:
                logger.error(f"Failed to log error to LangSmith: {langsmith_error}")
        
        # Re-raise the exception
        raise

class Query(BaseModel):
    task: str

class ToolRequest(BaseModel):
    tool_name: str
    input_data: dict

@app.get("/health")
def health():
    return {"status": "healthy", "agent_id": get_agent().agent_id}

@app.post("/ask")
async def ask(query: Query, request: Request):
    """Ask the agent a question with LangSmith tracing"""
    correlation_id = request.headers.get("x-correlation-id") or f"gen-{os.urandom(8).hex()}"
    start_time = datetime.utcnow()
    
    # Log request
    logger.info(f"Processing request: {query.task} (correlation_id: {correlation_id})")
    
    try:
        # Create a run in LangSmith
        run_id = None
        if client:
            run = client.create_run(
                name="agent_execution",
                run_type="chain",
                inputs={"input": query.task, "correlation_id": correlation_id},
                project_name=LANGCHAIN_PROJECT,
                start_time=start_time,
            )
            run_id = run.id
            logger.info(f"Started LangSmith run: {run_id}")
        
        # Execute the agent
        agent = get_agent()
        response = agent.run(query.task)
        
        # Log successful completion
        end_time = datetime.utcnow()
        if client and run_id:
            client.update_run(
                run_id=run_id,
                end_time=end_time,
                outputs={"output": response},
                status="success",
            )
        
        return {
            "agent_id": agent.agent_id,
            "response": response,
            "tools_available": len(agent.tools),
            "trace_url": f"{LANGCHAIN_ENDPOINT}/o/{LANGCHAIN_PROJECT}/r/{run_id}" if run_id else None
        }
        
    except Exception as e:
        # Log error
        error_msg = f"Error processing request: {str(e)}"
        logger.error(error_msg, exc_info=True)
        
        # Update run with error
        if client and run_id:
            client.update_run(
                run_id=run_id,
                end_time=datetime.utcnow(),
                error=error_msg,
                status="error",
            )
        
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "trace_url": f"{LANGCHAIN_ENDPOINT}/o/{LANGCHAIN_PROJECT}/r/{run_id}" if run_id else None
            }
        )

@app.get("/info")
def info():
    """Get agent information"""
    agent = get_agent()
    agents_list = agent.list_agents()
    return {
        "agent_id": agent.agent_id,
        "type": agent.agent_type,
        "system_prompt": agent.system_prompt,
        "tools": agent.tools,
        "other_agents": agents_list
    }

@app.post("/use-tool")
def use_tool(request: ToolRequest):
    """Execute a tool via meta-controller gateway"""
    try:
        agent = get_agent()
        result = agent.use_tool(request.tool_name, request.input_data)
        return {
            "agent_id": agent.agent_id,
            "tool": request.tool_name,
            "result": result
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
