"""Unit tests for SandboxDB and MockDataCatalog."""

from rca.sandbox.db_connector import SandboxDB
from rca.sandbox.mock_catalog import MockDataCatalog


def test_sandbox_db_query_execution():
    db = SandboxDB()
    _ = MockDataCatalog(db)

    res = db.execute_read_only("SELECT COUNT(*) as cnt FROM user_events")
    assert res["success"] is True
    assert res["row_count"] == 1
    assert res["rows"][0][0] == 5
    db.close()


def test_mock_catalog_report_metadata():
    db = SandboxDB()
    catalog = MockDataCatalog(db)
    meta = catalog.get_report_metadata("daily_active_users")

    assert meta is not None
    assert meta["report_name"] == "daily_active_users"
    assert "user_events" in meta["table_dependencies"]
    db.close()
