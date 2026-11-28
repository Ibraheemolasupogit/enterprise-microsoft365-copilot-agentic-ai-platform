"""Generate M20 evaluation portfolio summary without trailing-whitespace defects."""

from __future__ import annotations

from typing import Any

from agent_evaluation.markdown import render_markdown


def build_portfolio_summary(payload: dict[str, Any]) -> str:
    gate = payload["evaluation_gate"]
    debt = payload.get("verification_debt_closure") or {}
    counts = gate.get("metrics_summary", {}).get("counts", {})
    executed = counts.get("executed", 0)
    scenarios = sorted({c["scenario_id"] for c in payload.get("case_results", [])})

    closed = debt.get("closed_count", 0)
    partial = debt.get("partially_closed_count", 0)
    retained = debt.get("retained_count", 0)

    lines = [
        "# M20 evaluation portfolio summary (synthetic NOVA)",
        "",
        "**Milestone:** M20 — Agent Testing, Evaluation and Reliability",
        "**Evaluation mode:** deterministic local execution only (no LLM-as-judge, no Microsoft-hosted evaluation)",
        "",
        "## Scope",
        "",
        (
            "The M20 framework evaluates the enterprise agent chain through golden scenarios A–G, "
            "reusing M11/M12 benchmarks, M16 reliability probes, M17–M19 assurance boundaries and mutation reconciliation. "
            "Passing the M20 gate does **not** authorise Copilot rollout (M2 gate remains failed with 26 blockers)."
        ),
        "",
        "## Highlights",
        "",
        f"- **{executed}** golden evaluation cases across scenarios **{'–'.join(scenarios) if scenarios else 'n/a'}**.",
        "- **M16 mutation reconciliation** with durable operation identifiers and persisted business-record evidence.",
        f"- **Verification debt:** {closed} closed, {partial} partially closed, {retained} retained.",
        f"- **Evaluation gate:** {'passed' if gate.get('evaluation_gate_passed') else 'failed'} ({', '.join(gate.get('gate_failed_reasons') or []) or 'no failure reasons'}).",
        "",
        "## Artefact index",
        "",
        "| Artefact | Path |",
        "| --- | --- |",
        "| Evaluation gate | `agent_evaluation/output/evaluation_readiness_gate.json` |",
        "| Case results | `agent_evaluation/output/evaluation_case_results.json` |",
        "| Verification debt | `agent_evaluation/output/verification_debt_closure_register.json` |",
        "| Performance (local) | `agent_evaluation/output/local_performance_report.json` |",
        "| Microsoft mapping | `docs/agent-evaluation/microsoft-platform-evaluation-reference.md` |",
        "",
        "## Residual limitations",
        "",
        "See `agent_evaluation/output/residual_limitations.json`. Native Foundry, Fabric, Copilot Studio and production telemetry evaluation remain future authorised work.",
    ]
    return render_markdown(lines)