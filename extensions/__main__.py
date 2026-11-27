"""Generate M18 Foundry, Fabric and custom application evidence artefacts."""

from __future__ import annotations

import json

from extensions.fabric.analytical_engine import AllowlistedAnalyticalEngine
from extensions.foundry.governance import ModelGovernance
from extensions.observability.metrics import GLOBAL_EXTENSION_METRICS
from extensions.paths import DATA_DIR, OUTPUT_DIR, REFERENCE_DIR
from extensions.scenarios.custom_app import CustomApplicationScenario
from extensions.scenarios.scenario_d import ExecutiveOperationalIntelligenceScenarioD
from extensions.scenarios.scenario_f import SpecialistIntelligenceScenarioF


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scenario_d = ExecutiveOperationalIntelligenceScenarioD().run()
    scenario_f = SpecialistIntelligenceScenarioF().run()
    custom_app = CustomApplicationScenario().run()

    governance = ModelGovernance()
    catalogue = json.loads((DATA_DIR / "model_catalogue.json").read_text(encoding="utf-8"))
    engine = AllowlistedAnalyticalEngine()
    sample_queries = [engine.execute(qid) for qid in ("Q-COPILOT-ROLLOUT-EVIDENCE", "Q-ENDPOINT-COMPLIANCE")]

    _write("scenario_d_executive_operational_intelligence.json", scenario_d)
    _write("scenario_f_specialist_intelligence_extension.json", scenario_f)
    _write("custom_app_governed_access.json", custom_app)
    _write("model_catalogue_manifest.json", catalogue)
    _write(
        "semantic_contracts_manifest.json",
        json.loads((DATA_DIR / "semantic_contracts.json").read_text(encoding="utf-8")),
    )
    _write(
        "analytical_query_evidence.json",
        {
            "synthetic": True,
            "queries": [q.to_dict() for q in sample_queries],
            "native_fabric_executed": False,
        },
    )
    _write(
        "specialist_execution_traces.json",
        {
            "synthetic": True,
            "scenario_d_foundry": scenario_d.get("foundry_synthesis"),
            "scenario_f_foundry": scenario_f.get("foundry_synthesis"),
            "native_foundry_execution_verified": False,
        },
    )
    _write(
        "application_verification_report.json",
        {
            "milestone": "M18",
            "synthetic": True,
            "custom_app_scenario": custom_app,
            "native_m365_agents_sdk_verified": False,
            "local_app_executed": custom_app.get("passed"),
        },
    )
    _write(
        "extension_security_evaluation.json",
        {
            "milestone": "M18",
            "synthetic": True,
            "controls": [
                "model_allowlist_enforcement",
                "analytical_query_allowlist",
                "raw_sql_prohibited",
                "initiating_user_authorization",
                "custom_app_identity_spoofing_denial",
                "model_output_cannot_bypass_approval",
                "permission_aware_analytical_access",
                "prompt_injection_blocked",
                "grounding_citation_required",
            ],
            "model_policy_snapshot": governance.select_model(
                use_case="operational_incident_summarisation",
                data_classification="confidential",
                region="uksouth",
            ).to_dict(),
        },
    )
    _write(
        "extensions_operating_posture.json",
        {
            "milestone": "M18",
            "synthetic": True,
            "scenario_d_passed": bool(scenario_d.get("passed")),
            "scenario_f_passed": bool(scenario_f.get("passed")),
            "custom_app_passed": bool(custom_app.get("passed")),
            "live_foundry_executed": False,
            "live_fabric_executed": False,
            "native_m365_app_published": False,
            "metrics_summary": GLOBAL_EXTENSION_METRICS.summary(),
            "reference_artefacts": [
                str((REFERENCE_DIR / "foundry_specialist.reference.json").relative_to(REFERENCE_DIR.parent)),
                str((REFERENCE_DIR / "fabric_data_agent.reference.json").relative_to(REFERENCE_DIR.parent)),
                str((REFERENCE_DIR / "m365_agents_sdk.reference.json").relative_to(REFERENCE_DIR.parent)),
            ],
        },
    )

    passed = scenario_d.get("passed") and scenario_f.get("passed") and custom_app.get("passed")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())