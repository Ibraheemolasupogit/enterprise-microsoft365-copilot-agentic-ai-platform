"""Scenario D extension — executive operational intelligence with Fabric and Foundry."""

from __future__ import annotations

from typing import Any

from copilot.workplace.kpi import ExecutiveKpiCalculator
from copilot.workplace.scenarios.scenario_d import ExecutiveProductivityScenarioD
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.specialist import FoundrySpecialistService


class ExecutiveOperationalIntelligenceScenarioD:
    SCENARIO_KEY = "SCEN-D-executive-operational-intelligence"

    def __init__(self) -> None:
        self._base = ExecutiveProductivityScenarioD()
        self._analytics = GovernedFabricDataAgent()
        self._foundry = FoundrySpecialistService()
        self._kpi = ExecutiveKpiCalculator()

    def run(self) -> dict[str, Any]:
        base = self._base.run(human_review_completed=True, human_approval_recorded=True)
        kpi = self._kpi.calculate_all()

        analytical = self._analytics.answer(
            AnalyticalQuestion(
                question_key="copilot_rollout_evidence",
                business_terms=["service_case"],
            ),
            analytical_role_id="ROLE-EXEC-OPS",
        )
        sla_risk = self._analytics.answer(
            AnalyticalQuestion(question_key="operational_sla_at_risk", business_terms=["sla_breach_risk"]),
            analytical_role_id="ROLE-EXEC-OPS",
        )

        evidence = [
            {"source_id": "assessment/output/current_state_assessment.json", "authority": "M2_assessment", "excerpt_ref": "copilot_gate"},
            {"source_id": "copilot/output/scenario_d_executive_productivity.json", "authority": "M10_workplace", "excerpt_ref": "briefing"},
        ]
        request = self._foundry.build_request_from_orchestration(
            initiating_employee_id="STAFF-SYN-00005",
            orchestration_evidence=evidence,
            correlation_id="CORR-SCEN-D-EXT",
        )
        synthesis = self._foundry.synthesise(request)

        passed = (
            base.passed
            and analytical.ok
            and synthesis.ok
            and synthesis.human_escalation_required
            and not base.to_dict().get("live_copilot_executed")
        )

        return {
            "scenario_key": self.SCENARIO_KEY,
            "passed": passed,
            "base_scenario_d": base.to_dict(),
            "kpi_report": kpi,
            "analytical_enquiries": [analytical.to_dict(), sla_risk.to_dict()],
            "foundry_synthesis": synthesis.to_dict(),
            "uncertainty_handling": {
                "aggregate_missing_kpi_evidence": kpi.get("aggregate_missing_evidence", []),
                "synthetic_reasoning": True,
            },
            "human_review_required": True,
            "projected_not_realized_benefits": True,
            "synthetic": True,
            "live_fabric_executed": False,
            "live_foundry_executed": False,
        }