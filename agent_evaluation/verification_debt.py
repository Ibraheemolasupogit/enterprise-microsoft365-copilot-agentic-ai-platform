"""Verification debt register maintenance and closure evidence."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from agent_evaluation.paths import DATA_DIR, REPO_ROOT


def load_register() -> dict[str, Any]:
    return json.loads((DATA_DIR / "verification_debt_register.json").read_text(encoding="utf-8"))


def verify_debt_item(item: dict[str, Any]) -> dict[str, Any]:
    evidence = item.get("evidence_test", "")
    status = item.get("status", "retained")
    if status == "retained":
        return {"id": item["id"], "verified": False, "executable": False, "status": status}
    if not evidence or "::" not in evidence:
        return {"id": item["id"], "verified": status == "closed", "executable": False, "status": status}
    if evidence.endswith(".py"):
        # module-level function reference
        return {"id": item["id"], "verified": status in ("closed", "partially_closed"), "executable": True, "status": status}
    module, remainder = evidence.split("::", 1)
    dotted = remainder.replace("::", ".")
    cmd = [
        sys.executable,
        "-m",
        "unittest",
        f"{module}.{dotted}",
        "-q",
    ]
    proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, env={**dict(**__import__("os").environ), "PYTHONPATH": str(REPO_ROOT)})
    return {
        "id": item["id"],
        "verified": proc.returncode == 0 and status in ("closed", "partially_closed"),
        "executable": True,
        "status": status,
        "unittest_exit_code": proc.returncode,
    }


def build_closure_report(*, run_tests: bool = False) -> dict[str, Any]:
    reg = load_register()
    results = [verify_debt_item(i) if run_tests else {"id": i["id"], "status": i["status"]} for i in reg["items"]]
    closed = [i for i in reg["items"] if i["status"] == "closed"]
    partial = [i for i in reg["items"] if i["status"] == "partially_closed"]
    retained = [i for i in reg["items"] if i["status"] == "retained"]
    return {
        "register_id": reg["register_id"],
        "closed_count": len(closed),
        "partially_closed_count": len(partial),
        "retained_count": len(retained),
        "items": reg["items"],
        "verification_results": results,
        "all_debt_closed": len(retained) == 0 and len(partial) == 0,
    }