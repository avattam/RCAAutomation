"""Agent C: The Coder Agent (The Fixer)."""

import os
import json
import difflib
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from rca.agents.state import AgentState
from rca.sandbox.db_connector import SandboxDB
from rca.sandbox.mock_catalog import MockDataCatalog


def generate_diff(original: str, fixed: str, filename: str) -> str:
    """Generate unified diff between original and fixed code."""
    orig_lines = original.splitlines(keepends=True)
    fixed_lines = fixed.splitlines(keepends=True)
    diff = difflib.unified_diff(
        orig_lines,
        fixed_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}"
    )
    return "".join(diff)


def coder_node(state: AgentState) -> Dict[str, Any]:
    """
    Agent C Node: Generates code fix, unified diff, and pytest unit test.
    """
    logs = list(state.get("logs", []))
    logs.append("[Agent C - Coder]: Generating code fix and unit test verification...")

    context = state.get("context_package", {})
    rca = state.get("rca_report", {})
    original_code = context.get("source_code", "")
    file_path = context.get("file_path", "pipelines/reports/query.sql")
    report_name = context.get("report_name", "")

    api_key = os.getenv("OPENAI_API_KEY")
    code_fix_package: Dict[str, Any] = {}

    if api_key:
        try:
            llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=api_key)
            system_prompt = (
                "You are Agent C, a Senior Data Engineer & Fixer. "
                "Given the original code and the Root Cause Analysis, propose a clean, production-grade code fix. "
                "Return a JSON object: {\"fixed_code\": \"...\", \"explanation\": \"...\"}"
            )
            human_content = (
                f"Original Code:\n{original_code}\n\n"
                f"Root Cause Analysis:\n{json.dumps(rca, default=str)}"
            )
            response = llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_content)
            ])
            res_data = json.loads(response.content.strip().strip("```json").strip("```"))
            code_fix_package["fixed_code"] = res_data.get("fixed_code")
            code_fix_package["explanation"] = res_data.get("explanation")
        except Exception as e:
            logs.append(f"[Agent C - Coder]: LLM generation warning: {str(e)}. Using fallback fix generator.")

    if not code_fix_package.get("fixed_code"):
        # Fallback fix generator for sandbox scenarios
        if report_name == "daily_active_users":
            fixed_code = """-- Daily Active Users Aggregation Query (FIXED)
SELECT 
    event_date,
    COUNT(DISTINCT user_id) as active_users
FROM user_events
WHERE LOWER(status) = 'active'  -- FIX: Handle case insensitivity for status values
  AND event_date = '2026-08-10'
GROUP BY event_date;
"""
            explanation = "Updated status filter to `LOWER(status) = 'active'` to ensure uppercase/lowercase status values are matched."
        elif report_name == "monthly_revenue_summary":
            fixed_code = """-- Monthly Revenue Summary Query (FIXED)
SELECT 
    c.customer_id,
    c.customer_name,
    c.customer_type,
    COALESCE(SUM(s.amount), 0) + COALESCE(SUM(e.contract_amount), 0) as total_revenue
FROM customers c
LEFT JOIN subscriptions s ON c.customer_id = s.customer_id AND s.status = 'active' AND s.billing_cycle = '2026-08'
LEFT JOIN enterprise_contracts e ON c.customer_id = e.customer_id AND e.status = 'active' AND e.billing_cycle = '2026-08'
GROUP BY c.customer_id, c.customer_name, c.customer_type;
"""
            explanation = "Replaced INNER JOIN with LEFT JOIN on both `subscriptions` and `enterprise_contracts`, combining revenue streams via COALESCE."
        else:
            fixed_code = original_code
            explanation = "No automatic fix could be determined."

        code_fix_package["fixed_code"] = fixed_code
        code_fix_package["explanation"] = explanation

    # Verify fixed query in DuckDB sandbox
    db = SandboxDB()
    _ = MockDataCatalog(db)
    verification_res = db.execute_read_only(code_fix_package["fixed_code"])
    db.close()

    logs.append(f"[Agent C - Coder]: Fixed query tested in sandbox DB (Returned {verification_res['row_count']} rows).")

    # Generate unified diff
    diff_str = generate_diff(original_code, code_fix_package["fixed_code"], file_path)
    code_fix_package["diff"] = diff_str
    code_fix_package["original_code"] = original_code
    code_fix_package["file_path"] = file_path

    # Generate pytest code
    pytest_code = f"""import pytest
from rca.sandbox.db_connector import SandboxDB
from rca.sandbox.mock_catalog import MockDataCatalog

def test_fixed_report_query():
    db = SandboxDB()
    _ = MockDataCatalog(db)
    fixed_sql = \"\"\"{code_fix_package['fixed_code']}\"\"\"
    res = db.execute_read_only(fixed_sql)
    db.close()
    assert res["success"] is True, f"Query failed: {{res.get('error')}}"
    assert res["row_count"] > 0, "Fixed query returned 0 rows!"
"""
    code_fix_package["pytest_code"] = pytest_code

    logs.append("[Agent C - Coder]: Code fix package and pytest verification created. Ready for Human Gatekeeper.")

    return {
        "code_fix_package": code_fix_package,
        "status": "awaiting_human_approval",
        "logs": logs
    }
