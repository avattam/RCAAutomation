"""Mock Data Catalog and Database Provisioning Engine for RCA Testing Scenarios."""

from typing import Dict, Any, Optional
from rca.sandbox.db_connector import SandboxDB


class MockDataCatalog:
    """Provides mock enterprise schemas, datasets, and report catalog metadata."""

    def __init__(self, db: SandboxDB):
        self.db = db
        self._seed_database()

    def _seed_database(self):
        """Seed the DuckDB instance with realistic mock datasets."""
        setup_script = """
        -- Create users table
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER,
            username VARCHAR,
            email VARCHAR,
            user_status VARCHAR,
            created_at TIMESTAMP
        );

        INSERT INTO users VALUES
            (101, 'alice_w', 'alice@corp.com', 'active', '2026-01-15 10:00:00'),
            (102, 'bob_m', 'bob@corp.com', 'active', '2026-02-20 11:30:00'),
            (103, 'charlie_d', 'charlie@partner.org', 'active', '2026-03-05 09:15:00'),
            (104, 'diana_p', 'diana@corp.com', 'suspended', '2026-04-12 14:20:00');

        -- Create user_events table
        CREATE TABLE IF NOT EXISTS user_events (
            event_id INTEGER,
            user_id INTEGER,
            event_name VARCHAR,
            status VARCHAR,
            timestamp_utc TIMESTAMP,
            event_date DATE
        );

        INSERT INTO user_events VALUES
            (1001, 101, 'login', 'active', '2026-08-10 08:30:00', '2026-08-10'),
            (1002, 102, 'checkout', 'active', '2026-08-10 09:45:00', '2026-08-10'),
            (1003, 103, 'view_item', 'active', '2026-08-10 10:15:00', '2026-08-10'),
            (1004, 101, 'logout', 'active', '2026-08-10 11:00:00', '2026-08-10'),
            (1005, 104, 'login', 'suspended', '2026-08-10 12:00:00', '2026-08-10');

        -- Create customers table
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER,
            customer_name VARCHAR,
            customer_type VARCHAR
        );

        INSERT INTO customers VALUES
            (201, 'Acme Corp', 'STANDARD'),
            (202, 'Beta Tech', 'ENTERPRISE'),
            (203, 'Gamma Inc', 'STANDARD'),
            (204, 'Delta LLC', 'ENTERPRISE');

        -- Create subscriptions table
        CREATE TABLE IF NOT EXISTS subscriptions (
            sub_id INTEGER,
            customer_id INTEGER,
            amount DECIMAL(10,2),
            status VARCHAR,
            billing_cycle VARCHAR
        );

        INSERT INTO subscriptions VALUES
            (501, 201, 500.00, 'active', '2026-08'),
            (502, 203, 750.00, 'active', '2026-08');

        -- Create enterprise_contracts table
        CREATE TABLE IF NOT EXISTS enterprise_contracts (
            contract_id INTEGER,
            customer_id INTEGER,
            contract_amount DECIMAL(10,2),
            status VARCHAR,
            billing_cycle VARCHAR
        );

        INSERT INTO enterprise_contracts VALUES
            (701, 202, 5000.00, 'active', '2026-08'),
            (702, 204, 8500.00, 'active', '2026-08');
        """
        self.db.execute_raw(setup_script)

    def get_report_metadata(self, report_name: str) -> Optional[Dict[str, Any]]:
        """
        Look up report metadata, source code, and underlying query.
        """
        catalog = {
            "daily_active_users": {
                "report_name": "daily_active_users",
                "description": "Daily active user count aggregated by status and date",
                "table_dependencies": ["user_events"],
                "file_path": "pipelines/reports/daily_active_users.sql",
                "source_code": """-- Daily Active Users Aggregation Query
SELECT 
    event_date,
    COUNT(DISTINCT user_id) as active_users
FROM user_events
WHERE status = 'ACTIVE'  -- BUG: status values in table are stored as lowercase 'active'
  AND event_date = '2026-08-10'
GROUP BY event_date;
""",
                "schema": [
                    {"column_name": "event_date", "data_type": "DATE"},
                    {"column_name": "active_users", "data_type": "BIGINT"}
                ]
            },
            "monthly_revenue_summary": {
                "report_name": "monthly_revenue_summary",
                "description": "Monthly aggregated revenue across all customer accounts",
                "table_dependencies": ["customers", "subscriptions", "enterprise_contracts"],
                "file_path": "pipelines/reports/monthly_revenue.sql",
                "source_code": """-- Monthly Revenue Summary Query
SELECT 
    c.customer_id,
    c.customer_name,
    c.customer_type,
    SUM(s.amount) as total_revenue
FROM customers c
INNER JOIN subscriptions s ON c.customer_id = s.customer_id AND s.status = 'active'
WHERE s.billing_cycle = '2026-08'
GROUP BY c.customer_id, c.customer_name, c.customer_type;
-- BUG: Enterprise customers exist in enterprise_contracts, so INNER JOIN subscriptions drops Enterprise accounts!
""",
                "schema": [
                    {"column_name": "customer_id", "data_type": "INTEGER"},
                    {"column_name": "customer_name", "data_type": "VARCHAR"},
                    {"column_name": "customer_type", "data_type": "VARCHAR"},
                    {"column_name": "total_revenue", "data_type": "DECIMAL(10,2)"}
                ]
            }
        }
        return catalog.get(report_name.lower().strip())

    def list_scenarios() -> Dict[str, Any]:
        """Return predefined incident scenarios for testing."""
        return {
            "scenario_1": {
                "id": "scenario_1",
                "title": "Empty Daily Active Users (DAU) Report",
                "payload": "Report daily_active_users is returning 0 active users for date 2026-08-10 despite active user sessions recorded.",
                "report_name": "daily_active_users"
            },
            "scenario_2": {
                "id": "scenario_2",
                "title": "Missing Enterprise Accounts in Revenue Summary",
                "payload": "Monthly revenue summary for cycle 2026-08 is missing revenue for Enterprise tier customers (Beta Tech & Delta LLC).",
                "report_name": "monthly_revenue_summary"
            }
        }
