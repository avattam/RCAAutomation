"""Command Line Interface for running RCA Automation Workflows directly from terminal."""

import sys
import json
import argparse
from rca.api.main import trigger_rca, approve_rca_fix, TriggerRCARequest, HumanApprovalRequest
from rca.sandbox.mock_catalog import MockDataCatalog


def main():
    parser = argparse.ArgumentParser(
        description="Self-Healing Data Pipeline & Automated RCA CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # Command: trigger
    trigger_parser = subparsers.add_parser("trigger", help="Trigger RCA workflow")
    trigger_parser.add_argument("--payload", type=str, help="Error description or issue payload")
    trigger_parser.add_argument("--scenario", type=str, choices=["scenario_1", "scenario_2"], help="Predefined incident scenario ID")
    trigger_parser.add_argument("--auto-approve", action="store_true", help="Automatically approve code fix")

    # Command: scenarios
    subparsers.add_parser("scenarios", help="List predefined incident scenarios")

    args = parser.parse_args()

    if args.command == "scenarios":
        print("\n--- Predefined Incident Scenarios ---")
        scenarios = MockDataCatalog.list_scenarios()
        for s_id, s_info in scenarios.items():
            print(f"[{s_id}] {s_info['title']}:")
            print(f"  Payload: {s_info['payload']}\n")
        return

    if args.command == "trigger":
        payload = args.payload
        report_name = None

        if args.scenario:
            scenarios = MockDataCatalog.list_scenarios()
            if args.scenario in scenarios:
                payload = scenarios[args.scenario]["payload"]
                report_name = scenarios[args.scenario]["report_name"]

        if not payload:
            print("Error: Must provide --payload or --scenario.")
            sys.exit(1)

        print(f"\n🚀 Triggering Automated RCA Workflow...")
        print(f"Payload: {payload}\n")

        req = TriggerRCARequest(user_payload=payload, report_name=report_name)
        res = trigger_rca(req)
        thread_id = res["thread_id"]
        state = res["state"]

        print("--- Execution Trajectory Logs ---")
        for log in state.get("logs", []):
            print(log)

        print("\n--- Root Cause Analysis (RCA) Report ---")
        rca = state.get("rca_report") or {}
        print(f"Root Cause: {rca.get('root_cause_summary')}")
        print(f"Technical Findings: {rca.get('technical_findings')}")
        print(f"Confidence Score: {rca.get('confidence_score')}")

        print("\n--- Proposed Code Fix Diff ---")
        code_fix = state.get("code_fix_package") or {}
        print(code_fix.get("diff", "No diff available"))

        if args.auto_approve:
            print("\n⚡ Auto-approving fix via CLI flag...")
            app_req = HumanApprovalRequest(approved=True, feedback="Auto-approved via CLI", reviewer="CLI User")
            final_res = approve_rca_fix(thread_id, app_req)
            final_state = final_res["state"]

            print("\n--- Final Trajectory Logs ---")
            for log in final_state.get("logs", []):
                print(log)

            pr = final_state.get("git_pr_package") or {}
            print(f"\n✅ Git Branch Created: {pr.get('branch_name')}")
            print(f"✅ Pull Request Opened: {pr.get('pr_url')}")
        else:
            print(f"\n⏸️ Workflow suspended awaiting Human Gatekeeper approval.")
            print(f"Thread ID: {thread_id}")
            print(f"Run with FastAPI web dashboard or call approve endpoint to approve/reject.")


if __name__ == "__main__":
    main()
