"""Observability gap assessment across M1–M21 artefacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from enterprise_operations.paths import REPO_ROOT

_TELEMETRY_INVENTORY: list[dict[str, Any]] = [
    {
        "id": "INT-AUDIT",
        "name": "Integration tool audit log",
        "path": "integration/observability/audit.py",
        "emitted": True,
        "persisted": False,
        "source": "in_process",
        "notes": "GLOBAL_AUDIT_LOG — ephemeral unless scenario captures export",
    },
    {
        "id": "INT-METRICS",
        "name": "Integration invocation metrics",
        "path": "integration/observability/metrics.py",
        "emitted": True,
        "persisted": False,
        "source": "in_process",
    },
    {
        "id": "M17-ORCH-AUDIT",
        "name": "Multi-agent orchestration audit",
        "path": "multi_agent/observability/audit.py",
        "emitted": True,
        "persisted": False,
        "source": "scenario_execution",
    },
    {
        "id": "M19-SEC-AUDIT",
        "name": "Security audit contract",
        "path": "security_assurance/audit_contract.py",
        "emitted": True,
        "persisted": True,
        "source": "security_assurance/output",
    },
    {
        "id": "M20-EVAL",
        "name": "Agent evaluation case results",
        "path": "agent_evaluation/output/evaluation_case_results.json",
        "emitted": True,
        "persisted": True,
        "source": "deterministic_scenario",
    },
    {
        "id": "M21-GATES",
        "name": "Delivery gate results",
        "path": "platform_alm/output/delivery_gate_results.json",
        "emitted": True,
        "persisted": True,
        "source": "gate_execution",
    },
    {
        "id": "DURABLE-OPS",
        "name": "Durable operation ledger",
        "path": "integration/reliability/durable_operations.py",
        "emitted": True,
        "persisted": True,
        "source": "local_sqlite",
    },
    {
        "id": "AZURE-MONITOR",
        "name": "Azure Monitor / Application Insights",
        "path": None,
        "emitted": False,
        "persisted": False,
        "source": "native_platform_reference",
        "notes": "Not deployed — reference mapping only",
    },
    {
        "id": "M365-SERVICE-HEALTH",
        "name": "Microsoft 365 admin centre service health",
        "path": None,
        "emitted": False,
        "persisted": False,
        "source": "native_platform_reference",
    },
]


def _artefact_exists(rel: str | None) -> bool:
    if not rel:
        return False
    return (REPO_ROOT / rel).is_file()


def build_gap_assessment() -> dict[str, Any]:
    items = []
    for entry in _TELEMETRY_INVENTORY:
        copy = dict(entry)
        if entry.get("path") and entry["path"].endswith(".py"):
            copy["implemented"] = _artefact_exists(entry["path"])
        elif entry.get("path"):
            copy["artefact_present"] = _artefact_exists(entry["path"])
        items.append(copy)

    emitted = sum(1 for i in items if i.get("emitted"))
    persisted = sum(1 for i in items if i.get("persisted"))
    native_only = [i["id"] for i in items if i.get("source") == "native_platform_reference"]
    gaps = [
        "No verified native Azure Monitor or Sentinel ingestion",
        "In-process integration metrics lost between unrelated test runs unless exported",
        "Copilot Studio production analytics not evidenced",
        "Remote GitHub Actions execution not evidenced",
    ]

    m20_gate = REPO_ROOT / "agent_evaluation/output/evaluation_readiness_gate.json"
    m21_gate = REPO_ROOT / "platform_alm/output/release_readiness_assessment.json"
    gate_snapshot: dict[str, Any] = {}
    if m20_gate.is_file():
        gate_snapshot["m20_evaluation_gate_passed"] = json.loads(m20_gate.read_text(encoding="utf-8")).get(
            "evaluation_gate_passed"
        )
    if m21_gate.is_file():
        m21_payload = json.loads(m21_gate.read_text(encoding="utf-8"))
        gate_snapshot["m21_production_deployment_authorized"] = m21_payload.get("production_deployment_authorized")
        gate_snapshot["m21_local_release_ready"] = m21_payload.get("local_software_release_ready")

    return {
        "milestone": "M22",
        "synthetic": True,
        "inventory": items,
        "summary": {
            "telemetry_sources_catalogued": len(items),
            "actually_emitted_locally": emitted,
            "persisted_evidence_sources": persisted,
            "native_reference_only": native_only,
            "documented_gaps": gaps,
        },
        "preserved_mechanisms": [
            "integration.observability.audit",
            "integration.observability.metrics",
            "multi_agent.observability",
            "security_assurance.audit_contract",
            "agent_evaluation metrics and gate",
            "platform_alm gates",
        ],
        "independent_gates_snapshot": gate_snapshot,
    }