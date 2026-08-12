"""Modular Database Connector for running read-only queries in a sandboxed environment."""

import time
from typing import Any, Dict, List, Optional, Tuple
import duckdb
from rca.security.sql_safety import SQLSafetyValidator, QueryValidationError


class SandboxDB:
    """Read-only DB executor for DuckDB and SQLite sandboxes."""

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.connection = duckdb.connect(database=db_path)

    def execute_raw(self, sql_script: str) -> None:
        """Execute setup DDL/DML scripts (bypassing safety validator for setup only)."""
        self.connection.execute(sql_script)

    def execute_read_only(self, query: str) -> Dict[str, Any]:
        """
        Safely execute a read-only SELECT query.

        Returns:
            Dict containing 'columns', 'rows', 'row_count', 'execution_time_ms', 'error'.
        """
        # Validate query safety
        SQLSafetyValidator.validate(query)

        start_time = time.time()
        try:
            res = self.connection.execute(query)
            description = res.description
            columns = [desc[0] for desc in description] if description else []
            rows = res.fetchall()
            elapsed_ms = round((time.time() - start_time) * 1000, 2)

            return {
                "success": True,
                "columns": columns,
                "rows": [list(row) for row in rows],
                "row_count": len(rows),
                "execution_time_ms": elapsed_ms,
                "error": None
            }
        except Exception as e:
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            return {
                "success": False,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "execution_time_ms": elapsed_ms,
                "error": str(e)
            }

    def get_schema(self, table_name: str) -> List[Dict[str, str]]:
        """Retrieve schema column names and data types for a table."""
        res = self.execute_read_only(f"DESCRIBE {table_name}")
        if not res["success"]:
            return []
        
        schema_info = []
        for row in res["rows"]:
            schema_info.append({
                "column_name": str(row[0]),
                "data_type": str(row[1]),
                "nullability": str(row[2]) if len(row) > 2 else "YES"
            })
        return schema_info

    def close(self):
        """Close DB connection."""
        try:
            self.connection.close()
        except Exception:
            pass
