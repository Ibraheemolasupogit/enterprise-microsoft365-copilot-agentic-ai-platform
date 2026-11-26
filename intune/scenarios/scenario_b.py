"""Scenario B (clinical laptop failure) — endpoint portion only."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from intune.contracts import ServiceCaseContractStub
from intune.integration.entra import EntraIntuneIntegration
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.paths import CANONICAL_DATASET


SCENARIO_B_DEVICE = "DEV-SYN-00007"
SCENARIO_B_EMPLOYEE = "STAFF-SYN-00007"


@dataclass
class ScenarioBStep:
    step_id: str
    outcome: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioBResult:
    scenario_key: str
    device_id: str
    passed: bool
    steps: list[ScenarioBStep]
    service_case: ServiceCaseContractStub | None
    unresolved_escalation: bool
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_key": self.scenario_key,
            "device_id": self.device_id,
            "passed": self.passed,
            "steps": [{"step_id": s.step_id, "outcome": s.outcome, "detail": s.detail} for s in self.steps],
            "service_case": self.service_case.to_dict() if self.service_case else None,
            "unresolved_escalation": self.unresolved_escalation,
            "synthetic": self.synthetic,
            "live_remediation_claimed": False,
        }


class ClinicalLaptopFailureScenario:
    def __init__(
        self,
        workflow: DeviceLifecycleWorkflow | None = None,
        integration: EntraIntuneIntegration | None = None,
    ) -> None:
        self._workflow = workflow or DeviceLifecycleWorkflow()
        self._integration = integration or EntraIntuneIntegration(catalogue=self._workflow.catalogue)
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        user = next(
            (u for u in dataset["identity"]["entra_users"] if u["employee_id"] == SCENARIO_B_EMPLOYEE),
            None,
        )
        self._identity_id = user["entra_object_id_synthetic"] if user else "entra-STAFF-SYN-00007"

    def run(self, *, auto_remediate: bool = True, force_unresolved: bool = False) -> ScenarioBResult:
        steps: list[ScenarioBStep] = []
        device_id = SCENARIO_B_DEVICE

        steps.append(ScenarioBStep("device_failure_detected", "recorded", {"device_id": device_id}))

        assess = self._workflow.assess_compliance(device_id)
        steps.append(
            ScenarioBStep(
                "compliance_assessment",
                assess.status,
                {"reason_codes": assess.reason_codes, "phase": assess.lifecycle_phase},
            )
        )

        access_before = self._integration.evaluate_access(
            identity_id=self._identity_id,
            employee_id=SCENARIO_B_EMPLOYEE,
            device_id=device_id,
        )
        steps.append(
            ScenarioBStep(
                "access_decision_pre_remediation",
                access_before.ca_decision,
                access_before.to_dict(),
            )
        )

        troubleshoot_auth = self._workflow.request_remediation(
            device_id,
            role_id="ROLE-EMPLOYEE",
            approved_troubleshooting=False,
        )
        steps.append(
            ScenarioBStep(
                "unauthorized_remediation_attempt",
                troubleshoot_auth.status,
                {"reason_codes": troubleshoot_auth.reason_codes},
            )
        )

        remed_req = self._workflow.request_remediation(
            device_id,
            role_id="ROLE-HELPDESK",
            approved_troubleshooting=True,
            idempotency_key="scen-b-remediation",
        )
        steps.append(
            ScenarioBStep("approved_troubleshooting_remediation_request", remed_req.status, remed_req.to_dict())
        )

        service_case: ServiceCaseContractStub | None = None
        unresolved = False

        if auto_remediate and not force_unresolved:
            remed = self._workflow.simulate_remediation(device_id)
            steps.append(ScenarioBStep("simulated_remediation", remed.status, remed.to_dict()))
            reassess = self._workflow.assess_compliance(device_id)
            steps.append(
                ScenarioBStep("reassessment", reassess.status, {"reason_codes": reassess.reason_codes})
            )
            access_after = self._integration.access_after_remediation(
                identity_id=self._identity_id,
                employee_id=SCENARIO_B_EMPLOYEE,
                device_id=device_id,
            )
            steps.append(
                ScenarioBStep("access_restoration", access_after.ca_decision, access_after.to_dict())
            )
            passed = (
                troubleshoot_auth.status == "denied"
                and remed_req.status == "remediation_approved"
                and access_after.ca_decision == "allow"
                and access_after.device_compliance_used == "compliant"
            )
        else:
            unresolved = True
            service_case = ServiceCaseContractStub(
                case_id="CASE-SYN-SCEN-B-ESCALATION",
                title="Clinical laptop compliance unresolved — service desk escalation",
                category="endpoint_management",
                device_id=device_id,
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                status="escalated",
                queue_id="QUEUE-SYN-IT-SUPPORT",
            )
            steps.append(ScenarioBStep("service_desk_escalation", "escalated", service_case.to_dict()))
            passed = troubleshoot_auth.status == "denied" and remed_req.status == "remediation_approved"

        return ScenarioBResult(
            scenario_key="SCEN-B-laptop-lifecycle",
            device_id=device_id,
            passed=passed,
            steps=steps,
            service_case=service_case,
            unresolved_escalation=unresolved,
        )