"""Copilot Studio deployment readiness — live publication denied (M9 gates)."""

from __future__ import annotations

from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.operations_concierge.studio_manifest import CopilotStudioReferenceValidator


class OperationsConciergeDeploymentReadiness:
    def assess(self) -> dict[str, Any]:
        m2 = build_report()
        rollout = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=m2["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=m2["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=m2["maturity"]["overall_maturity_score"],
            human_change_approval=False,
            live_licence_assignment_requested=False,
        )
        manifest = CopilotStudioReferenceValidator().validate()
        return {
            "synthetic": True,
            "milestone": "M12",
            "agent_id": "AGENT-SYN-OPS",
            "live_copilot_studio_publication_permitted": False,
            "copilot_studio_executed": False,
            "rollout_authorization": rollout.to_dict(),
            "m2_gate_passed": m2["copilot_readiness"]["readiness_gate_passed"],
            "m2_blocker_count": m2["copilot_readiness"]["blockers"]["blocker_count"],
            "m2_maturity_score": m2["maturity"]["overall_maturity_score"],
            "reference_configuration_validation": manifest.to_dict(),
            "solution_export_import_executed": False,
            "prerequisites_reference": "docs/copilot/copilot-studio-security-alm.md",
            "dataverse_implementation": "planned_m13",
            "dynamics_integration": "implemented_m14",
        }