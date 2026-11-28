"""M24 portfolio assurance — generate catalogue and evaluate final gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_evaluation.markdown import render_markdown
from portfolio_assurance.catalogue import build_claims_matrix, build_evidence_catalogue
from portfolio_assurance.demo import run_evidence_demo, run_quick_demo
from portfolio_assurance.gate import evaluate_portfolio_gate
from portfolio_assurance.paths import DOCS_PORTFOLIO, OUTPUT_DIR, REPO_ROOT


def _write_json(name: str, payload: dict) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def _write_assurance_report(gate: dict) -> None:
    lines = [
        "# M24 portfolio assurance report (synthetic NOVA)",
        "",
        f"**Gate passed:** {gate['portfolio_assurance_gate_passed']}",
        f"**Local portfolio acceptance recommended:** {gate['local_portfolio_acceptance_recommended']}",
        f"**Native deployment authorised:** {gate['native_deployment_authorised']}",
        f"**Publication authorised:** {gate['public_repository_publication_authorised']}",
        "",
        "## Failures",
    ]
    if gate["failures"]:
        lines.extend(f"- {f}" for f in gate["failures"])
    else:
        lines.append("- None")
    lines.extend(["", gate["disclaimer"]])
    DOCS_PORTFOLIO.mkdir(parents=True, exist_ok=True)
    (DOCS_PORTFOLIO / "portfolio-assurance-report.md").write_text(render_markdown(lines), encoding="utf-8")
    print(f"Wrote {DOCS_PORTFOLIO / 'portfolio-assurance-report.md'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="M24 final portfolio assurance")
    parser.add_argument("--quick-demo", action="store_true", help="Run quick portfolio demonstration")
    parser.add_argument("--evidence-demo", action="store_true", help="Run deeper evidence demonstration")
    args = parser.parse_args(argv)

    if args.quick_demo:
        return run_quick_demo()
    if args.evidence_demo:
        return run_evidence_demo()

    catalogue = build_evidence_catalogue()
    claims = build_claims_matrix()
    _write_json("evidence_catalogue.json", catalogue)
    _write_json("claims_to_evidence_matrix.json", claims)
    gate = evaluate_portfolio_gate()
    _write_json("portfolio_assurance_gate.json", {k: v for k, v in gate.items() if k not in ("evidence_catalogue", "claims_matrix")})
    _write_assurance_report(gate)

    if not gate["portfolio_assurance_gate_passed"]:
        print("M24 portfolio assurance gate FAILED:", ", ".join(gate["failures"]), file=sys.stderr)
        return 1
    print("M24 portfolio assurance gate passed (local acceptance only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())