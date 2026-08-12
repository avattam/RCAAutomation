"""LangGraph Workflow Graph assembly for RCA Multi-Agent System."""

from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from rca.agents.state import AgentState
from rca.agents.triage_agent import triage_node
from rca.agents.debugger_agent import debugger_node
from rca.agents.coder_agent import coder_node
from rca.git.git_manager import GitManager


def human_gatekeeper_node(state: AgentState) -> Dict[str, Any]:
    """
    Human Gatekeeper Node: Waits for human approval or rejection of the proposed fix.
    """
    logs = list(state.get("logs", []))
    human = state.get("human_approval") or {}
    
    if not human:
        logs.append("[Human Gatekeeper]: Workflow suspended. Awaiting human review & approval...")
        return {
            "status": "awaiting_human_approval",
            "logs": logs
        }

    if human.get("approved"):
        logs.append(f"[Human Gatekeeper]: Fix APPROVED by human reviewer ({human.get('reviewer', 'Human')}). Feedback: '{human.get('feedback', 'LGTM')}'")
        return {
            "status": "approved",
            "logs": logs
        }
    else:
        logs.append(f"[Human Gatekeeper]: Fix REJECTED by human reviewer ({human.get('reviewer', 'Human')}). Reason: '{human.get('feedback', 'No reason given')}'")
        return {
            "status": "rejected",
            "logs": logs
        }


def git_publisher_node(state: AgentState) -> Dict[str, Any]:
    """
    Git Publisher Node: Runs pytest verification and opens Pull Request after human approval.
    """
    logs = list(state.get("logs", []))
    logs.append("[Git Publisher]: Running unit tests on proposed code fix...")

    code_fix = state.get("code_fix_package", {})
    context = state.get("context_package", {})
    pytest_code = code_fix.get("pytest_code", "")

    # Run pytest verification
    test_result = GitManager.run_unit_tests(pytest_code)
    test_status_str = "PASSED" if test_result["success"] else "FAILED"
    logs.append(f"[Git Publisher]: Pytest Verification {test_status_str}.")

    # Create PR package
    pr_package = GitManager.create_pull_request(
        report_name=state.get("report_name", "report"),
        file_path=context.get("file_path", "pipelines/query.sql"),
        diff=code_fix.get("diff", ""),
        explanation=code_fix.get("explanation", ""),
        test_output=test_result["output"]
    )

    logs.append(f"[Git Publisher]: Git Branch '{pr_package['branch_name']}' created & PR opened successfully!")
    logs.append(f"[Git Publisher]: PR Link: {pr_package['pr_url']}")

    return {
        "git_pr_package": pr_package,
        "status": "completed",
        "logs": logs
    }


def route_after_gatekeeper(state: AgentState) -> str:
    """Conditional router following human gatekeeper decision."""
    status = state.get("status")
    if status == "approved":
        return "git_publisher"
    return END


def create_rca_graph():
    """Build and compile the LangGraph workflow with memory checkpointer."""
    workflow = StateGraph(AgentState)

    # Add Nodes
    workflow.add_node("triage", triage_node)
    workflow.add_node("debugger", debugger_node)
    workflow.add_node("coder", coder_node)
    workflow.add_node("human_gatekeeper", human_gatekeeper_node)
    workflow.add_node("git_publisher", git_publisher_node)

    # Add Edges
    workflow.add_edge(START, "triage")
    workflow.add_edge("triage", "debugger")
    workflow.add_edge("debugger", "coder")
    workflow.add_edge("coder", "human_gatekeeper")

    workflow.add_conditional_edges(
        "human_gatekeeper",
        route_after_gatekeeper,
        {
            "git_publisher": "git_publisher",
            END: END
        }
    )
    workflow.add_edge("git_publisher", END)

    memory = MemorySaver()
    # Interrupt before human_gatekeeper so human can review proposed fix
    compiled_graph = workflow.compile(checkpointer=memory, interrupt_before=["human_gatekeeper"])
    return compiled_graph
