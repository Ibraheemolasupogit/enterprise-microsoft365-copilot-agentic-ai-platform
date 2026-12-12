"""Device lifecycle simulation — enrolment through retirement."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from intune.authorization import IntuneAuthorizationService
from intune.compliance.engine import CompliancePolicyEngine
from intune.contracts import AuditEvent, LifecyclePhase
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.simulation.clock import remediation_evidence_timestamp
from intune.simulation.state import DeviceSimulationState


@dataclass
class LifecycleOperationResult:
    device_id: str
    status: str
    lifecycle_phase: str | None
    reason_codes: list[str] = field(default_factory=list)
    audit_event_id: str | None = None
    idempotent_replay: bool = False
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "status": self.status,
            "lifecycle_phase": self.lifecycle_phase,
            "reason_codes": self.reason_codes,
            "audit_event_id": self.audit_event_id,
            "idempotent_replay": self.idempotent_replay,
            "synthetic": self.synthetic,
            "canonical_dataset_mutated": False,
        }


class DeviceLifecycleWorkflow:
    def __init__(
        self,
        catalogue: DeviceInventoryCatalogue | None = None,
        simulation: DeviceSimulationState | None = None,
        compliance: CompliancePolicyEngine | None = None,
        authz: IntuneAuthorizationService | None = None,
    ) -> None:
        self._sim = simulation or DeviceSimulationState()
        self._catalogue = catalogue or DeviceInventoryCatalogue(simulation=self._sim)
        self._compliance = compliance or CompliancePolicyEngine(catalogue=self._catalogue)
        self._authz = authz or IntuneAuthorizationService()

    @property
    def catalogue(self) -> DeviceInventoryCatalogue:
        return self._catalogue

    def _audit(self, event_type: str, device_id: str, actor_role_id: str, details: dict[str, Any]) -> str:
        event_id = str(uuid.uuid4())
        self._sim.record_audit(
            AuditEvent(
                event_type=event_type,
                device_id=device_id,
                actor_role_id=actor_role_id,
                idempotency_key=details.get("idempotency_key"),
                details={**details, "audit_event_id": event_id},
            ).__dict__
        )
        return event_id

    def enrol(
        self,
        device_id: str,
        *,
        actor_role_id: str = "ROLE-HELPDESK",
        idempotency_key: str | None = None,
    ) -> LifecycleOperationResult:
        key = idempotency_key or f"enrol-{device_id}"
        if not self._sim.claim_idempotency(key):
            phase = self._sim.device_phase(device_id)
            return LifecycleOperationResult(
                device_id, "idempotent_replay", phase, idempotent_replay=True
            )
        ok, errors = self._sim.transition(device_id, LifecyclePhase.ENROLLED.value)
        if not ok:
            return LifecycleOperationResult(device_id, "failed", None, errors)
        self._sim.patch_device(
            device_id,
            {"enrolment_state": "enrolled", "management_state": "managed"},
        )
        eid = self._audit("device_enrolled", device_id, actor_role_id, {"idempotency_key": key})
        return LifecycleOperationResult(device_id, "simulated_executed", LifecyclePhase.ENROLLED.value, audit_event_id=eid)

    def assign(self, device_id: str, employee_id: str, *, actor_role_id: str = "ROLE-HELPDESK") -> LifecycleOperationResult:
        ok, errors = self._sim.transition(device_id, LifecyclePhase.ASSIGNED.value)
        if not ok:
            return LifecycleOperationResult(device_id, "failed", None, errors)
        self._sim.patch_device(device_id, {"employee_id": employee_id})
        eid = self._audit("device_assigned", device_id, actor_role_id, {"employee_id": employee_id})
        return LifecycleOperationResult(device_id, "simulated_executed", LifecyclePhase.ASSIGNED.value, audit_event_id=eid)

    def apply_configuration(self, device_id: str, *, actor_role_id: str = "ROLE-HELPDESK") -> LifecycleOperationResult:
        ok, errors = self._sim.transition(device_id, LifecyclePhase.CONFIGURED.value)
        if not ok:
            return LifecycleOperationResult(device_id, "failed", None, errors)
        eid = self._audit("device_configured", device_id, actor_role_id, {})
        return LifecycleOperationResult(device_id, "simulated_executed", LifecyclePhase.CONFIGURED.value, audit_event_id=eid)

    def assess_compliance(self, device_id: str) -> LifecycleOperationResult:
        result = self._compliance.assess(device_id)
        phase = LifecyclePhase.COMPLIANCE_EVALUATED.value
        current = self._sim.device_phase(device_id)
        if current is None:
            self._sim.patch_device(
                device_id,
                {"compliance_state": result.overall_state, "lifecycle_phase": phase},
            )
        else:
            self._sim.patch_device(device_id, {"compliance_state": result.overall_state})
            ok, errors = self._sim.transition(device_id, phase)
            if not ok and self._sim.device_phase(device_id) != phase:
                self._sim.patch_device(device_id, {"lifecycle_phase": phase})
        return LifecycleOperationResult(
            device_id,
            "assessed",
            phase,
            result.reason_codes,
        )

    def request_remediation(
        self,
        device_id: str,
        *,
        role_id: str,
        approved_troubleshooting: bool,
        idempotency_key: str | None = None,
    ) -> LifecycleOperationResult:
        auth = self._authz.authorize_remediation(
            role_id=role_id,
            action="device.remediate.compliance",
            device_id=device_id,
            approved_troubleshooting=approved_troubleshooting,
        )
        if auth.decision != "allow":
            return LifecycleOperationResult(device_id, "denied", None, auth.reason_codes)
        key = idempotency_key or f"remediate-{device_id}"
        if not self._sim.claim_idempotency(key):
            return LifecycleOperationResult(
                device_id, "idempotent_replay", self._sim.device_phase(device_id), idempotent_replay=True
            )
        ok, errors = self._sim.transition(device_id, LifecyclePhase.REMEDIATION_IN_PROGRESS.value)
        if not ok:
            return LifecycleOperationResult(device_id, "failed", None, errors)
        eid = self._audit(
            "remediation_requested",
            device_id,
            role_id,
            {"idempotency_key": key, "approved_troubleshooting": approved_troubleshooting},
        )
        return LifecycleOperationResult(
            device_id,
            "remediation_approved",
            LifecyclePhase.REMEDIATION_IN_PROGRESS.value,
            audit_event_id=eid,
        )

    def simulate_remediation(self, device_id: str, *, steps: list[str] | None = None) -> LifecycleOperationResult:
        steps = steps or ["enable_encryption", "refresh_endpoint_protection", "apply_security_updates"]
        device = self._catalogue.get_device(device_id)
        os_version = device.os_version
        if device.operating_system.lower() == "ios" and os_version < "17.0":
            os_version = "17.4"
        if device.operating_system.lower() == "windows" and os_version < "10.0.22000":
            os_version = "10.0.22631"
        self._sim.patch_device(
            device_id,
            {
                "encryption_enabled": True,
                "endpoint_protection_active": True,
                "security_updates_compliant": True,
                "device_risk_level": "none",
                "password_policy_compliant": True,
                "management_state": "managed",
                "os_version": os_version,
                "compliance_evidence_at": remediation_evidence_timestamp(),
                "compliance_state": "compliant",
            },
        )
        self._sim.transition(device_id, LifecyclePhase.COMPLIANCE_EVALUATED.value)
        self._audit("remediation_completed", device_id, "ROLE-HELPDESK", {"steps": steps})
        return LifecycleOperationResult(device_id, "remediated", LifecyclePhase.COMPLIANCE_EVALUATED.value)

    def retire(self, device_id: str, *, role_id: str = "ROLE-HELPDESK") -> LifecycleOperationResult:
        auth = self._authz.authorize_remediation(role_id=role_id, action="device.retire", device_id=device_id)
        if auth.decision != "allow":
            return LifecycleOperationResult(device_id, "denied", None, auth.reason_codes)
        self._sim.transition(device_id, LifecyclePhase.RETIRING.value)
        self._sim.patch_device(device_id, {"enrolment_state": "retired", "management_state": "retired"})
        self._sim.transition(device_id, LifecyclePhase.RETIRED.value)
        eid = self._audit("device_retired", device_id, role_id, {})
        return LifecycleOperationResult(device_id, "retired", LifecyclePhase.RETIRED.value, audit_event_id=eid)

    def plan_reassignment(self, device_id: str, new_employee_id: str) -> LifecycleOperationResult:
        ok, errors = self._sim.transition(device_id, LifecyclePhase.REASSIGNMENT_PENDING.value)
        if not ok:
            return LifecycleOperationResult(device_id, "failed", None, errors)
        self._sim.patch_device(device_id, {"pending_employee_id": new_employee_id})
        return LifecycleOperationResult(
            device_id, "reassignment_planned", LifecyclePhase.REASSIGNMENT_PENDING.value
        )