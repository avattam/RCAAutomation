"""Agent A: The Triage & Context Agent (The Investigator)."""

import os
import json
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from rca.agents.state import AgentState
from rca.security.pii_masker import PIIMasker
from rca.sandbox.db_connector import SandboxDB
from rca.sandbox.mock_catalog import MockDataCatalog


def triage_node(state: AgentState) -> Dict[str, Any]:
    """
    Agent A Node: Parses user incident payload, masks PII, and retrieves source code & schema metadata.
    """
    logs = list(state.get("logs", []))
    logs.append("[Agent A - Triage]: Initiating triage and context extraction...")

    user_payload = state["user_payload"]
    masker = PIIMasker()
    masked_payload, pii_map = masker.mask(user_payload)
    logs.append(f"[Agent A - Triage]: Sanitized payload with {len(pii_map)} PII tokens masked.")

    # Determine report name via LLM or catalog fallback
    report_name = state.get("report_name")
    api_key = os.getenv("OPENAI_API_KEY")

    if not report_name and api_key:
        try:
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=api_key)
            system_prompt = (
                "You are Agent A, a Data Pipeline Triage Specialist. "
                "Analyze the incident report and extract the target report_name. "
                "Return a JSON object: {\"report_name\": \"...\", \"summary\": \"...\"}"
            )
            response = llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=masked_payload)
            ])
            data = json.loads(response.content.strip().strip("```json").strip("```"))
            report_name = data.get("report_name")
        except Exception as e:
            logs.append(f"[Agent A - Triage]: LLM parsing warning: {str(e)}. Falling back to direct matching.")

    if not report_name:
        # Direct keyword matching fallback
        payload_lower = masked_payload.lower()
        if "daily_active_users" in payload_lower or "dau" in payload_lower:
            report_name = "daily_active_users"
        elif "revenue" in payload_lower or "monthly_revenue" in payload_lower:
            report_name = "monthly_revenue_summary"
        else:
            report_name = "daily_active_users"

    logs.append(f"[Agent A - Triage]: Target report identified as '{report_name}'.")

    # Fetch context from Sandbox DB & Catalog
    db = SandboxDB()
    catalog = MockDataCatalog(db)
    meta = catalog.get_report_metadata(report_name)

    if not meta:
        db.close()
        return {
            "status": "error",
            "error": f"Report metadata for '{report_name}' not found in catalog.",
            "logs": logs
        }

    # Gather table schemas
    table_schemas = {}
    for tbl in meta.get("table_dependencies", []):
        table_schemas[tbl] = db.get_schema(tbl)

    db.close()

    context_package = {
        "report_name": meta["report_name"],
        "description": meta["description"],
        "file_path": meta["file_path"],
        "source_code": meta["source_code"],
        "table_dependencies": meta["table_dependencies"],
        "table_schemas": table_schemas
    }

    logs.append("[Agent A - Triage]: Context Package built successfully with source code & schemas.")

    return {
        "report_name": report_name,
        "masked_payload": masked_payload,
        "pii_mapping": pii_map,
        "context_package": context_package,
        "status": "triage_completed",
        "logs": logs
    }
