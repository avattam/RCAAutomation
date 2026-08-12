"""Unit tests for FastAPI REST endpoints."""

from fastapi.testclient import TestClient
from rca.api.main import app

client = TestClient(app)


def test_get_scenarios_endpoint():
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    data = response.json()
    assert "scenario_1" in data
    assert "scenario_2" in data


def test_trigger_and_approve_flow():
    # 1. Trigger RCA
    trigger_resp = client.post("/api/rca/trigger", json={
        "user_payload": "Report daily_active_users returned 0 rows",
        "report_name": "daily_active_users"
    })
    assert trigger_resp.status_code == 200
    res_data = trigger_resp.json()
    thread_id = res_data["thread_id"]
    assert res_data["status"] == "awaiting_human_approval"

    # 2. Get status
    status_resp = client.get(f"/api/rca/status/{thread_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "awaiting_human_approval"

    # 3. Approve fix
    approve_resp = client.post(f"/api/rca/approve/{thread_id}", json={
        "approved": True,
        "feedback": "Approved via API test",
        "reviewer": "API Tester"
    })
    assert approve_resp.status_code == 200
    final_data = approve_resp.json()
    assert final_data["status"] == "completed"
    assert final_data["state"]["git_pr_package"]["pr_url"] is not None
