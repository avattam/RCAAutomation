"""FastAPI application serving REST endpoints and Web Dashboard UI."""

import os
import uuid
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from rca.agents.graph import create_rca_graph
from rca.sandbox.mock_catalog import MockDataCatalog

app = FastAPI(
    title="Self-Healing Data Pipeline & Automated RCA Workflow",
    description="Agentic multi-agent system powered by LangGraph, OpenAI GPT-4o, and DuckDB",
    version="0.1.0"
)

# Store in-memory graphs and thread states
graph = create_rca_graph()
thread_states: Dict[str, Dict[str, Any]] = {}


class TriggerRCARequest(BaseModel):
    user_payload: str
    report_name: Optional[str] = None


class HumanApprovalRequest(BaseModel):
    approved: bool
    feedback: Optional[str] = "Approved fix."
    reviewer: Optional[str] = "Data Engineer"


@app.get("/api/scenarios")
def get_scenarios():
    """Return available mock incident testing scenarios."""
    return MockDataCatalog.list_scenarios()


@app.post("/api/rca/trigger")
def trigger_rca(req: TriggerRCARequest):
    """
    Trigger a new RCA workflow for a data pipeline incident.
    """
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "thread_id": thread_id,
        "user_payload": req.user_payload,
        "report_name": req.report_name,
        "masked_payload": None,
        "pii_mapping": {},
        "context_package": None,
        "rca_report": None,
        "code_fix_package": None,
        "human_approval": None,
        "git_pr_package": None,
        "status": "started",
        "logs": [f"[System]: Incident workflow initialized for thread {thread_id[:8]}."],
        "error": None
    }

    # Stream graph execution until interrupt_before=["human_gatekeeper"]
    final_state = initial_state
    for event in graph.stream(initial_state, config=config):
        for node_name, node_state in event.items():
            final_state.update(node_state)

    thread_states[thread_id] = final_state

    return {
        "thread_id": thread_id,
        "status": final_state.get("status"),
        "state": final_state
    }


@app.get("/api/rca/status/{thread_id}")
def get_rca_status(thread_id: str):
    """Fetch current state, RCA report, diff, and logs for a given thread_id."""
    if thread_id not in thread_states:
        raise HTTPException(status_code=404, detail="Thread ID not found")
    return thread_states[thread_id]


@app.post("/api/rca/approve/{thread_id}")
def approve_rca_fix(thread_id: str, req: HumanApprovalRequest):
    """
    Human-in-the-loop gatekeeper endpoint to approve or reject a proposed fix.
    """
    if thread_id not in thread_states:
        raise HTTPException(status_code=404, detail="Thread ID not found")

    current_state = thread_states[thread_id]
    config = {"configurable": {"thread_id": thread_id}}

    approval_payload = {
        "approved": req.approved,
        "feedback": req.feedback,
        "reviewer": req.reviewer
    }

    # Update graph state at checkpoint and resume execution
    graph.update_state(config, {"human_approval": approval_payload})

    final_state = current_state
    for event in graph.stream(None, config=config):
        for node_name, node_state in event.items():
            if isinstance(node_state, dict):
                final_state.update(node_state)

    thread_states[thread_id] = final_state

    return {
        "thread_id": thread_id,
        "status": final_state.get("status"),
        "state": final_state
    }


# Mount Frontend UI static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend")

if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    def read_index():
        return FileResponse(os.path.join(frontend_dir, "index.html"))
