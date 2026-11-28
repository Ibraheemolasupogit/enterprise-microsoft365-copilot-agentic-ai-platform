"""Generate M20 evaluation evidence artefacts."""

from __future__ import annotations

import argparse
import json
import sys

from agent_evaluation.paths import DATA_DIR, OUTPUT_DIR
from agent_evaluation.runner import run_evaluation, write_outputs

EXIT_OK = 0
EXIT_GATE_FAILED = 1
EXIT_EXECUTION_FAILED = 2


def _write_manifest() -> None:
    manifest = {
        "manifest_id": "NOVA-M20-EVAL-MANIFEST",
        "synthetic": True,
        "artefacts": [
            "agent_evaluation/data/golden_evaluation_dataset.json",
            "agent_evaluation/data/evaluation_threshold_policy.json",
            "agent_evaluation/data/verification_debt_register.json",
            "docs/agent-evaluation/microsoft-platform-evaluation-reference.md",
            "docs/architecture/decisions/ADR-030-enterprise-agent-evaluation-reliability.md",
        ],
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "evaluation_dataset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def run_strict(*, report_only: bool = False) -> int:
    """Execute evaluation, write artefacts, return process exit code."""
    from agent_evaluation.policy_paths import resolve_threshold_policy_path

    try:
        resolve_threshold_policy_path()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_EXECUTION_FAILED

    try:
        payload = run_evaluation()
    except Exception as exc:  # noqa: BLE001 — surfaced as non-zero exit for validation hooks
        print(f"Evaluation execution failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_EXECUTION_FAILED

    required = [
        DATA_DIR / "golden_evaluation_dataset.json",
        DATA_DIR / "evaluation_threshold_policy.json",
    ]
    for path in required:
        if not path.is_file():
            print(f"Missing required evaluation evidence: {path}", file=sys.stderr)
            return EXIT_EXECUTION_FAILED

    write_outputs(payload)
    _write_manifest()
    print(f"Wrote evaluation artefacts to {OUTPUT_DIR}")

    if report_only:
        return EXIT_OK

    if payload["evaluation_gate"]["evaluation_gate_passed"]:
        return EXIT_OK
    reasons = payload["evaluation_gate"].get("gate_failed_reasons") or []
    print(f"Evaluation gate failed: {', '.join(reasons)}", file=sys.stderr)
    return EXIT_GATE_FAILED


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NOVA M20 local evaluation (strict acceptance by default).")
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Write diagnostic artefacts and exit 0 when execution succeeds, even if the gate fails.",
    )
    args = parser.parse_args(argv)
    return run_strict(report_only=args.report_only)


if __name__ == "__main__":
    raise SystemExit(main())