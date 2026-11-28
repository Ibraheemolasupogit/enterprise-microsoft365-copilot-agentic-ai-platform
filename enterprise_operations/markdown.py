"""Markdown reports for M22 human-readable artefacts."""

from __future__ import annotations

from typing import Any

from agent_evaluation.markdown import render_markdown


def render_operating_model() -> str:
    return """# NOVA enterprise operating model (M22)

## Purpose

Coordinate Microsoft 365-centred operations across identity, endpoint, security, agents, integration, data and release governance using a single local observability contract.

## Cadence

| Cadence | Forum | Outcomes |
| --- | --- | --- |
| Daily | Operational monitoring | Alert triage, service desk queue |
| Daily | Incident review | Open incident ownership |
| Weekly | Service reliability review | Error budget and integration failures |
| Weekly | Agent quality review | M20 findings and operational cases |
| Monthly | Security and governance review | Policy denials and controls |
| Monthly | Capacity and cost review | Configurable cost model updates |
| Monthly | Release planning | M21 gate posture |
| Quarterly | Agent portfolio review | Lifecycle transitions |
| Periodic | Access and ownership review | Entra and agent inventory |
| After incident | Post-incident learning | Runbook and evaluation updates |

## Improvement routing

Findings may become incident remediation, problem investigation, backlog items, new evaluation cases, security control changes, ADRs or release candidates.
"""


def render_gap_assessment_md(gap: dict[str, Any]) -> str:
    lines = [
        "# Observability gap assessment (M22)",
        "",
        f"Telemetry sources catalogued: **{gap['summary']['telemetry_sources_catalogued']}**.",
        f"Actually emitted locally: **{gap['summary']['actually_emitted_locally']}**.",
        f"Persisted evidence sources: **{gap['summary']['persisted_evidence_sources']}**.",
        "",
        "## Documented gaps",
    ]
    for item in gap["summary"]["documented_gaps"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Preserved mechanisms")
    for item in gap.get("preserved_mechanisms", []):
        lines.append(f"- `{item}`")
    return render_markdown(lines)