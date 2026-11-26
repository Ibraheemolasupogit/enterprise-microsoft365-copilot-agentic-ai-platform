"""Generate M17 multi-agent orchestration evidence artefacts."""

from __future__ import annotations

import json

from multi_agent.observability.audit import GLOBAL_ORCHESTRATION_AUDIT
from multi_agent.observability.metrics import GLOBAL_METRICS
from multi_agent.paths import DATA_DIR, OUTPUT_DIR
from multi_agent.registry.governed_registry import GovernedAgentRegistry
from multi_agent.scenario_f import ScenarioFMultiAgentOperations


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scenario = ScenarioFMultiAgentOperations().run()
    registry = GovernedAgentRegistry()
    protocol = json.loads((DATA_DIR / "protocol_metadata.json").read_text(encoding="utf-8"))

    _write("scenario_f_multi_agent_operations.json", scenario)
    _write(
        "agent_registry_manifest.json",
        {
            "registry_id": "NOVA-A2A-REGISTRY-001",
            "agents": registry.list_agents(),
            "health": registry.health_snapshot(),
        },
    )
    _write(
        "a2a_protocol_execution_evidence.json",
        {
            **protocol,
            "scenario_f_passed": bool(scenario.get("passed")),
            "audit_record_count": len(GLOBAL_ORCHESTRATION_AUDIT.list_records()),
        },
    )
    _write("orchestration_operating_posture.json", {
        "milestone": "M17",
        "synthetic": True,
        "a2a_protocol_executed": True,
        "live_entra_a2a_verified": False,
        "native_copilot_studio_a2a_verified": False,
        "native_foundry_a2a_verified": False,
        "scenario_f_passed": bool(scenario.get("passed")),
        "metrics_summary": GLOBAL_METRICS.summary(),
    })
    _write(
        "orchestration_security_evaluation.json",
        {
            "milestone": "M17",
            "synthetic": True,
            "controls": [
                "registry_endpoint_allowlist",
                "capability_contract_validation",
                "synthetic_bearer_authentication",
                "signed_delegation_assertion_binding",
                "initiating_user_metadata_binding",
                "delegation_depth_limits",
                "delegation_cycle_detection",
                "specialist_onward_delegation_denial",
                "context_envelope_minimisation",
                "mcp_boundary_via_m16_stdio",
                "human_approval_independent_boundary",
            ],
            "denial_probe": scenario.get("primary_execution", {}).get("denial_probe"),
        },
    )
    _write("orchestration_trace.json", {"records": GLOBAL_ORCHESTRATION_AUDIT.list_records()[-120:]})
    return 0 if scenario.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())