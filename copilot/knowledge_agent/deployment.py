"""Declarative agent deployment readiness — live deployment denied via M9 gates."""

from __future__ import annotations

from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.knowledge_agent.manifest import DeclarativeAgentPackageValidator


class KnowledgeAgentDeploymentReadiness:
    def assess(self) -> dict[str, Any]:
        m2 = build_report()
        rollout = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=m2["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=m2["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=m2["maturity"]["overall_maturity_score"],
            human_change_approval=False,
            live_licence_assignment_requested=False,
        )
        manifest = DeclarativeAgentPackageValidator().validate()
        return {
            "synthetic": True,
            "milestone": "M11",
            "agent_id": "AGENT-SYN-KNOWLEDGE",
            "live_deployment_permitted": False,
            "rollout_authorization": rollout.to_dict(),
            "m2_gate_passed": m2["copilot_readiness"]["readiness_gate_passed"],
            "m2_blocker_count": m2["copilot_readiness"]["blockers"]["blocker_count"],
            "m2_maturity_score": m2["maturity"]["overall_maturity_score"],
            "package_validation": manifest.to_dict(),
            "prerequisites_reference": "docs/copilot/declarative-agent-deployment-runbook.md",
            "agents_toolkit_required": True,
            "tenant_configuration_status": "reference_only",
            "pilot_deployment": "blocked",
            "rollback_documented": True,
        }