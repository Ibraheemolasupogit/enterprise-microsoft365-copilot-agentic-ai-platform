"""Generate M9 Copilot readiness and M10 workplace productivity artefacts."""

from __future__ import annotations

import json

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.capability.catalogue import CapabilityCatalogue
from copilot.evaluation.roai import RoaiEstimationEngine
from copilot.paths import DATA_DIR, OUTPUT_DIR
from copilot.pilot.selection import PilotSelectionEngine
from copilot.readiness.integrated import IntegratedCopilotReadinessEngine
from copilot.usecases.prioritisation import UseCasePrioritisationEngine
from copilot.workplace.evaluation import WorkplaceEvaluationEngine
from copilot.workplace.engine import WorkplaceScenarioEngine
from copilot.workplace.kpi import ExecutiveKpiCalculator
from copilot.workplace.scenarios.scenario_d import ExecutiveProductivityScenarioD
from copilot.knowledge_agent.deployment import KnowledgeAgentDeploymentReadiness
from copilot.knowledge_agent.evaluation import KnowledgeAgentEvaluationEngine
from copilot.knowledge_agent.manifest import DeclarativeAgentPackageValidator
from copilot.knowledge_agent.scenario_c import PolicyKnowledgeScenarioC
from copilot.workplace.security_audit import WorkplaceSecurityAudit
from copilot.operations_concierge.deployment import OperationsConciergeDeploymentReadiness
from copilot.operations_concierge.evaluation import OperationsConciergeEvaluationEngine
from copilot.operations_concierge.scenario_b import OperationsConciergeScenarioB
from copilot.operations_concierge.studio_manifest import CopilotStudioReferenceValidator


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    m2 = build_report()
    gate = m2["copilot_readiness"]["readiness_gate_passed"]
    blockers = m2["copilot_readiness"]["blockers"]["blocker_count"]
    maturity = m2["maturity"]["overall_maturity_score"]

    capability = CapabilityCatalogue().assess_entitlements()
    readiness = IntegratedCopilotReadinessEngine().assess()
    cohort = PilotSelectionEngine().select(deployment_gates_resolved=False)
    prioritisation = UseCasePrioritisationEngine().prioritise()
    evaluation_plan = json.loads((DATA_DIR / "evaluation_contract.json").read_text(encoding="utf-8"))
    evaluation_plan["pilot_status"] = "design-only"
    evaluation_plan["live_pilot_outcomes"] = None

    roai = RoaiEstimationEngine().estimate(
        {
            "pilot_seats": 7,
            "months": 6,
            "copilot_licence_cost_per_seat_month_gbp": 30.0,
            "champion_hourly_rate_gbp": 45.0,
            "training_cost_one_off_gbp": 5000.0,
            "estimated_hours_saved_per_user_month": None,
            "blended_hourly_rate_gbp": None,
        }
    )

    auth = CopilotRolloutAuthorization().authorise(
        m2_gate_passed=gate,
        blocker_count=blockers,
        maturity_score=maturity,
        human_change_approval=False,
        live_licence_assignment_requested=False,
    )

    operating = {
        "synthetic": True,
        "pilot_charter_reference": "docs/copilot/pilot-charter.md",
        "adoption_wave": "WAVE-2",
        "rollout_authorization": auth.to_dict(),
        "rollback_criteria": [
            "DLP or oversharing regression",
            "Security incident attributed to Copilot usage",
            "Failed human approval control",
            "Licence or funding withdrawal",
        ],
        "m3_remediation_mapped": True,
        "unresolved_gaps_marked_remediated": False,
    }

    _write("capability_entitlement_assessment.json", capability)
    _write("copilot_readiness_assessment.json", readiness)
    _write("pilot_cohort_proposal.json", cohort)
    _write("use_case_prioritisation.json", prioritisation)
    _write("pilot_evaluation_plan.json", evaluation_plan)
    _write("roai_illustration.json", roai)
    _write("pilot_operating_model.json", operating)

    workplace = WorkplaceScenarioEngine().run_all()
    _write("workplace_scenario_samples.json", workplace)

    scenario_d = ExecutiveProductivityScenarioD().run()
    _write("scenario_d_executive_productivity.json", scenario_d.to_dict())

    _write("executive_kpi_report.json", ExecutiveKpiCalculator().calculate_all())
    _write("workplace_evaluation_benchmarks.json", WorkplaceEvaluationEngine().run_benchmarks())
    _write("workplace_security_audit.json", WorkplaceSecurityAudit().run())

    prompt_catalogue = json.loads((DATA_DIR / "prompt_catalogue.json").read_text(encoding="utf-8"))
    prompt_catalogue["live_copilot_executed"] = False
    _write("prompt_catalogue_manifest.json", prompt_catalogue)

    m10_rollout = {
        "synthetic": True,
        "milestone": "M10",
        "live_copilot_executed": False,
        "live_rollout_permitted": auth.live_rollout_permitted,
        "m2_gate_passed": gate,
        "scenario_d_passed": scenario_d.passed,
    }
    _write("workplace_operating_posture.json", m10_rollout)

    scenario_c = PolicyKnowledgeScenarioC().run()
    _write("scenario_c_policy_knowledge.json", scenario_c.to_dict())

    package_validation = DeclarativeAgentPackageValidator().validate()
    _write("declarative_agent_package_validation.json", package_validation.to_dict())

    evaluation = KnowledgeAgentEvaluationEngine().run()
    _write("knowledge_agent_evaluation_report.json", evaluation)

    corpus_manifest = json.loads((DATA_DIR / "knowledge_corpus_index.json").read_text(encoding="utf-8"))
    corpus_manifest["milestone"] = "M11"
    corpus_manifest["coverage_domains"] = corpus_manifest.get("policy_domains", [])
    corpus_manifest["live_copilot_executed"] = False
    _write("knowledge_corpus_manifest.json", corpus_manifest)

    deployment = KnowledgeAgentDeploymentReadiness().assess()
    _write("knowledge_agent_deployment_readiness.json", deployment)

    m11_posture = {
        "synthetic": True,
        "milestone": "M11",
        "live_copilot_executed": False,
        "live_deployment_permitted": False,
        "scenario_c_passed": scenario_c.passed,
        "package_structural_validation_passed": package_validation.structural_validation_passed,
        "package_official_json_schema_validated": package_validation.official_json_schema_validated,
        "evaluation_all_cases_passed": evaluation["all_cases_passed"],
        "rollout_authorization": deployment["rollout_authorization"],
    }
    _write("knowledge_agent_operating_posture.json", m11_posture)

    scenario_b = OperationsConciergeScenarioB().run()
    _write("scenario_b_operations_concierge.json", scenario_b)

    studio_validation = CopilotStudioReferenceValidator().validate()
    _write("operations_concierge_studio_validation.json", studio_validation.to_dict())

    ops_evaluation = OperationsConciergeEvaluationEngine().run()
    _write("operations_concierge_evaluation_report.json", ops_evaluation)

    ops_tools = json.loads((DATA_DIR / "operations_concierge_tools.json").read_text(encoding="utf-8"))
    ops_tools["milestone"] = "M12"
    ops_tools["copilot_studio_executed"] = False
    _write("operations_concierge_tool_catalogue_manifest.json", ops_tools)

    ops_deployment = OperationsConciergeDeploymentReadiness().assess()
    _write("operations_concierge_deployment_readiness.json", ops_deployment)

    m12_posture = {
        "synthetic": True,
        "milestone": "M12",
        "agent_id": "AGENT-SYN-OPS",
        "copilot_studio_executed": False,
        "live_copilot_studio_publication_permitted": False,
        "scenario_b_passed": bool(scenario_b.get("passed")),
        "studio_structural_validation_passed": studio_validation.structural_validation_passed,
        "evaluation_all_cases_passed": ops_evaluation["all_cases_passed"],
        "rollout_authorization": ops_deployment["rollout_authorization"],
        "m2_gate_passed": gate,
    }
    _write("operations_concierge_operating_posture.json", m12_posture)

    m12_ok = (
        scenario_c.passed
        and bool(scenario_b.get("passed"))
        and ops_evaluation["all_cases_passed"]
        and studio_validation.structural_validation_passed
        and not auth.live_rollout_permitted
    )
    return 0 if m12_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())