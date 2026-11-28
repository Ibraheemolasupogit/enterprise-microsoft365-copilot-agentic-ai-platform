"""Bounded portfolio demonstration entry points."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _run(cmd: list[str]) -> int:
    env = {**dict(__import__("os").environ), "PYTHONPATH": str(REPO)}
    proc = subprocess.run(cmd, cwd=REPO, env=env)
    return proc.returncode


def run_quick_demo() -> int:
    print("=== NOVA Portfolio — Quick demonstration (synthetic) ===")
    print("Organisation: fictional NOVA Healthcare Services (48 FTE synthetic estate)")
    from assessment.engine.report import build_report

    report = build_report()
    print(f"Maturity: {report['maturity']['overall_maturity_score']}/5")
    print(f"Copilot readiness blockers: {report['copilot_readiness']['blockers']['blocker_count']}")
    print(f"Copilot gate passed: {report['copilot_readiness']['readiness_gate_passed']}")

    code = _run([sys.executable, "-m", "copilot"])
    if code != 0:
        return code
    code = _run([sys.executable, "-m", "security_assurance"])
    if code != 0:
        return code
    code = _run([sys.executable, "-m", "business_transformation"])
    if code != 0:
        return code
    fin = json.loads((REPO / "business_transformation/output/financial_model.json").read_text(encoding="utf-8"))
    print(f"Three-year TCO (GBP): {fin['tco']['three_year_tco_gbp_pence'] / 100:,.2f}")
    print(f"NPV (GBP): {fin['npv']['npv_gbp_pence'] / 100:,.2f}")
    print(f"Investment attractive: {fin.get('investment_attractive')}")
    print("Quick demonstration complete.")
    return 0


def run_evidence_demo() -> int:
    print("=== NOVA Portfolio — Evidence mode (selected modules) ===")
    modules = [
        [sys.executable, "-m", "dynamics365"],
        [sys.executable, "-m", "multi_agent"],
        [sys.executable, "-m", "agent_evaluation"],
        [sys.executable, "-m", "enterprise_operations"],
    ]
    for cmd in modules:
        code = _run(cmd)
        if code != 0:
            print(f"Subprocess failed: {' '.join(cmd)} (exit {code})", file=sys.stderr)
            return code
    print("Evidence mode module chain completed.")
    return 0