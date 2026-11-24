"""Run the Milestone 2 assessment engine.

Usage:
    python3 -m assessment.engine
"""

from __future__ import annotations

import sys

from .report import build_report, write_report
from .validate import ValidationError


def main() -> int:
    try:
        path = write_report()
        report = build_report()
    except ValidationError as exc:
        print("Assessment validation failed:", file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    maturity = report["maturity"]["overall_maturity_score"]
    gate = report["copilot_readiness"]["readiness_gate_passed"]
    blockers = report["copilot_readiness"]["blockers"]["blocker_count"]
    print(f"Wrote {path}")
    print(f"Overall maturity score: {maturity}")
    print(f"Copilot readiness gate passed: {gate}")
    print(f"Blocker count: {blockers}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
