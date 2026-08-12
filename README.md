# Self-Healing Data Pipeline & Automated Root Cause Analysis (RCA) System

An enterprise multi-agent workflow powered by **LangGraph**, **OpenAI GPT-4o**, **DuckDB**, **FastAPI**, and a **Modern Web Dashboard**.

## Key Features
- **Agent A (Investigator / Triage)**: Sanitizes user payloads (PII tokenization) and retrieves target report source code & schemas.
- **Agent B (Analyst / Debugger)**: Executes read-only queries in DuckDB sandbox, compares expected vs actual counts, and pinpoints root cause.
- **Agent C (Fixer / Coder)**: Generates corrected code, unified diffs, and pytest unit test verifications.
- **Human Gatekeeper**: Interactive Web Dashboard gate allowing engineers to review reasoning, inspect code diffs, and approve/reject fixes.
- **Git Manager**: Runs pytest and opens Pull Requests upon human approval.

## Quick Start

### 1. Install Dependencies
```bash
python3 -m pip install -e .
```

### 2. Set API Key (Optional for LLM reasoning)
```bash
export OPENAI_API_KEY="your_key_here"
```

### 3. Run FastAPI Web Dashboard
```bash
python3 -m uvicorn rca.api.main:app --reload --port 8000
```
Open `http://localhost:8000` in your browser.

### 4. Run CLI
```bash
python3 -m rca.cli trigger --scenario scenario_1 --auto-approve
```
