"""Unit tests for LangGraph agent workflow and state transitions."""

from rca.agents.graph import create_rca_graph


def test_agent_graph_execution_trajectory():
    graph = create_rca_graph()
    thread_id = "test-thread-101"
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "thread_id": thread_id,
        "user_payload": "Report daily_active_users returned 0 active users for date 2026-08-10",
        "report_name": "daily_active_users",
        "status": "started",
        "logs": []
    }

    final_state = initial_state
    for event in graph.stream(initial_state, config=config):
        for node_name, node_state in event.items():
            final_state.update(node_state)

    # Workflow should stop before human_gatekeeper
    assert final_state["status"] == "awaiting_human_approval"
    assert final_state["context_package"] is not None
    assert final_state["rca_report"] is not None
    assert final_state["code_fix_package"] is not None

    # Now simulate human approval resume
    approval_input = {
        "human_approval": {
            "approved": True,
            "feedback": "LGTM, verified in sandbox DB.",
            "reviewer": "Test Lead"
        }
    }

    graph.update_state(config, approval_input)

    resumed_state = final_state
    for event in graph.stream(None, config=config):
        for node_name, node_state in event.items():
            if isinstance(node_state, dict):
                resumed_state.update(node_state)

    assert resumed_state["status"] == "completed"
    assert resumed_state["git_pr_package"] is not None
    assert "rca-fix" in resumed_state["git_pr_package"]["branch_name"]
