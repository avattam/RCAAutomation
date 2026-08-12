"""LangGraph State definition for the RCA Agentic Workflow."""

from typing import Dict, Any, List, Optional, TypedDict


class AgentState(TypedDict):
    """Shared state passed between LangGraph agent nodes."""

    thread_id: str
    user_payload: str
    report_name: Optional[str]
    masked_payload: Optional[str]
    pii_mapping: Optional[Dict[str, str]]

    # Agent A Output: Context Package
    context_package: Optional[Dict[str, Any]]

    # Agent B Output: Debugger RCA Report
    rca_report: Optional[Dict[str, Any]]

    # Agent C Output: Code Fix & Test Package
    code_fix_package: Optional[Dict[str, Any]]

    # Human Gatekeeper State
    human_approval: Optional[Dict[str, Any]]

    # Git Manager Output
    git_pr_package: Optional[Dict[str, Any]]

    # Workflow tracking
    status: str
    logs: List[str]
    error: Optional[str]
