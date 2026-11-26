"""Scenario E — security incident workflow (SCEN-E-security-incident)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from defender.authorization import DefenderAuthorizationService
from defender.contracts import IncidentSeverity
from defender.correlation.engine import IncidentCorrelationEngine
from defender.incident.lifecycle import IncidentLifecycleService
from defender.integration.intune_signals import EndpointSignalBridge
from defender.simulation.summary import SimulatedIncidentSummary

SCENARIO_E_INCIDENT = "INC-SYN-00077"
SCENARIO_E_DEVICE = "DEV-SYN-00007"


@dataclass
class ScenarioEStep:
    step_id: str
    outcome: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioEResult:
    scenario_key: str
    incident_id: str
    passed: bool
    steps: list[ScenarioEStep]
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_key": self.scenario_key,
            "incident_id": self.incident_id,
            "passed": self.passed,
            "steps": [{"step_id": s.step_id, "outcome": s.outcome, "detail": s.detail} for s in self.steps],
            "synthetic": self.synthetic,
            "live_containment_claimed": False,
            "security_copilot_executed": False,
        }


class SecurityIncidentScenarioE:
    def __init__(self) -> None:
        self._correlation = IncidentCorrelationEngine()
        self._lifecycle = IncidentLifecycleService()
        self._authz = DefenderAuthorizationService()
        self._endpoint = EndpointSignalBridge()
        self._summary = SimulatedIncidentSummary()

    def run(
        self,
        *,
        containment_approved: bool = True,
        approval_revalidated: bool = True,
        attempt_unauthorized_containment: bool = True,
    ) -> ScenarioEResult:
        steps: list[ScenarioEStep] = []
        incidents = self._correlation.correlate()
        incident = next((i for i in incidents if i.incident_id == SCENARIO_E_INCIDENT), None)
        if not incident:
            return ScenarioEResult("SCEN-E-security-incident", SCENARIO_E_INCIDENT, False, steps)

        steps.append(
            ScenarioEStep(
                "security_signal_ingested",
                "recorded",
                {"alert_ids": incident.alert_ids, "severity": incident.severity.value},
            )
        )

        triage = self._lifecycle.triage(incident)
        steps.append(ScenarioEStep("incident_triage", "triaged", triage.to_dict()))

        read_auth = self._authz.authorize(
            role_id="ROLE-SEC-READER",
            action="security.incident.read",
            incident_id=incident.incident_id,
        )
        steps.append(ScenarioEStep("read_authorization", read_auth.decision, read_auth.to_dict()))

        endpoint = self._endpoint.risk_payload(SCENARIO_E_DEVICE)
        evidence = self._lifecycle.collect_evidence(incident, endpoint_signals=endpoint)
        inv_auth = self._authz.authorize(
            role_id="ROLE-SEC-ANALYST",
            action="security.evidence.collect",
            incident_id=incident.incident_id,
        )
        steps.append(
            ScenarioEStep(
                "evidence_retrieval",
                "collected" if inv_auth.decision == "allow" else "denied",
                {"authorization": inv_auth.to_dict(), "evidence": evidence.to_dict()},
            )
        )

        summary = self._summary.generate(evidence)
        steps.append(
            ScenarioEStep(
                "ai_assisted_summary_simulation",
                "simulated",
                {**summary, "note": "Not Security Copilot execution"},
            )
        )

        steps.append(
            ScenarioEStep(
                "analyst_assessment",
                "recorded",
                {"severity": incident.severity.value, "escalation": triage.escalation_required},
            )
        )

        if attempt_unauthorized_containment:
            bad = self._authz.authorize(
                role_id="ROLE-SEC-READER",
                action="security.incident.contain",
                incident_id=incident.incident_id,
                human_approval=False,
            )
            steps.append(
                ScenarioEStep("unauthorized_containment_attempt", bad.decision, bad.to_dict())
            )

        contain = self._authz.authorize(
            role_id="ROLE-SEC-ANALYST",
            action="security.incident.contain",
            incident_id=incident.incident_id,
            human_approval=containment_approved,
            approval_revalidated=approval_revalidated,
        )
        containment_status = "approved_simulated" if contain.decision == "allow" else "denied"
        steps.append(
            ScenarioEStep(
                "approved_containment",
                containment_status,
                contain.to_dict(),
            )
        )

        audit = {
            "audit_event_id": "AUDIT-SYN-00001",
            "incident_id": incident.incident_id,
            "containment_authorized": contain.decision == "allow",
        }
        steps.append(ScenarioEStep("audit_evidence", "recorded", audit))

        unauthorized_denied = any(
            s.step_id == "unauthorized_containment_attempt" and s.outcome == "deny" for s in steps
        )
        passed = (
            read_auth.decision == "allow"
            and inv_auth.decision == "allow"
            and contain.decision == "allow"
            and unauthorized_denied
        )
        return ScenarioEResult("SCEN-E-security-incident", incident.incident_id, passed, steps)