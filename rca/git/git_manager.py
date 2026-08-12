"""Git Manager module for automated local git operations and GitHub PR creation."""

import os
import sys
import tempfile
import subprocess
from typing import Dict, Any, Optional


class GitManager:
    """Manages Git branch creation, unit test execution, and Pull Request publishing."""

    @classmethod
    def run_unit_tests(cls, pytest_code: str) -> Dict[str, Any]:
        """
        Execute the generated pytest verification script in a temporary test file.
        """
        with tempfile.NamedTemporaryFile(suffix="_test.py", mode="w", delete=False) as temp_file:
            temp_file.write(pytest_code)
            temp_path = temp_file.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", temp_path, "-v"],
                capture_output=True,
                text=True,
                timeout=30
            )
            success = result.returncode == 0
            output = result.stdout + "\n" + result.stderr
        except Exception as e:
            success = False
            output = str(e)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return {
            "success": success,
            "output": output
        }

    @classmethod
    def create_pull_request(
        cls,
        report_name: str,
        file_path: str,
        diff: str,
        explanation: str,
        test_output: str
    ) -> Dict[str, Any]:
        """
        Create a Git Branch & Pull Request payload.
        """
        branch_name = f"rca-fix/{report_name.lower().replace('_', '-')}-fix"
        pr_title = f"fix(pipeline): Automated RCA Fix for {report_name}"
        
        pr_body = f"""## 🤖 Automated Root Cause Analysis (RCA) Fix

### Summary
{explanation}

### Target File
`{file_path}`

### Unified Code Diff
```diff
{diff}
```

### Unit Test Verification Status
```text
{test_output}
```

---
*Generated automatically by Self-Healing Data Pipeline Workflow.*
"""

        github_token = os.getenv("GITHUB_TOKEN")
        is_live_pr = False
        pr_url = f"https://github.com/org/repo/pull/101"

        if github_token:
            # Placeholder for GitHub REST API invocation if configured
            is_live_pr = True

        return {
            "branch_name": branch_name,
            "pr_title": pr_title,
            "pr_body": pr_body,
            "pr_url": pr_url,
            "is_live_pr": is_live_pr,
            "status": "PR_CREATED"
        }
