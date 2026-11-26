"""Typed endpoint management contracts (Milestone 7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

OwnershipType = Literal["corporate", "personal", "unknown"]
EnrolmentState = Literal["not_enrolled", "enrolled", "pending_wipe", "retired"]
ManagementState = Literal["managed", "partially_managed", "unmanaged", "retired"]
ComplianceState = Literal["compliant", "non_compliant", "unknown"]
PolicyKind = Literal["compliance_policy", "configuration_profile", "endpoint_security_baseline"]


class LifecyclePhase(str, Enum):
    UNENROLLED = "unenrolled"
    ENROLLED = "enrolled"
    ASSIGNED = "assigned"
    CONFIGURED = "configured"
    COMPLIANCE_EVALUATED = "compliance_evaluated"
    REMEDIATION_IN_PROGRESS = "remediation_in_progress"
    RETIRING = "retiring"
    RETIRED = "retired"
    REASSIGNMENT_PENDING = "reassignment_pending"


@dataclass(frozen=True)
class ManagedDeviceRecord:
    """Merged view: M4 device + Intune overlay (M4 file never mutated)."""

    device_id: str
    employee_id: str | None
    ownership: OwnershipType
    operating_system: str
    os_version: str
    enrolment_state: EnrolmentState
    management_state: ManagementState
    compliance_state: ComplianceState
    encryption_enabled: bool
    endpoint_protection_active: bool
    security_updates_compliant: bool
    password_policy_compliant: bool
    managed_device_required: bool
    device_risk_level: str
    compliance_evidence_at: str | None
    azure_ad_device_id: str
    site_id: str | None
    synthetic: bool = True

    def to_graph_managed_device(self) -> dict[str, Any]:
        return {
            "id": self.azure_ad_device_id,
            "deviceName": self.device_id,
            "userPrincipalName": None,
            "operatingSystem": self.operating_system,
            "osVersion": self.os_version,
            "managementAgent": "mdm" if self.management_state == "managed" else "none",
            "complianceState": self.compliance_state,
            "isEncrypted": self.encryption_enabled,
            "enrolledDateTime": "2026-01-15T09:00:00Z",
            "deviceOwnership": self.ownership,
            "synthetic": self.synthetic,
        }


@dataclass
class PolicyEvaluationFinding:
    policy_id: str
    policy_kind: PolicyKind
    state: ComplianceState
    reason_code: str


@dataclass
class ComplianceAssessmentResult:
    device_id: str
    overall_state: ComplianceState
    reason_codes: list[str]
    findings: list[PolicyEvaluationFinding]
    fail_closed: bool
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "overall_state": self.overall_state,
            "reason_codes": self.reason_codes,
            "findings": [
                {
                    "policy_id": f.policy_id,
                    "policy_kind": f.policy_kind,
                    "state": f.state,
                    "reason_code": f.reason_code,
                }
                for f in self.findings
            ],
            "fail_closed": self.fail_closed,
            "synthetic": self.synthetic,
        }


@dataclass
class ServiceCaseContractStub:
    """Downstream Dynamics 365 service case shape for M14 — not implemented."""

    case_id: str
    title: str
    category: str
    device_id: str
    requester_employee_id: str
    status: Literal["open", "in_progress", "resolved", "escalated"]
    queue_id: str
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "title": self.title,
            "category": self.category,
            "device_id": self.device_id,
            "requester_employee_id": self.requester_employee_id,
            "status": self.status,
            "queue_id": self.queue_id,
            "synthetic": self.synthetic,
            "dynamics_implementation": "m14_local_simulation",
        }


@dataclass
class AuditEvent:
    event_type: str
    device_id: str
    actor_role_id: str
    idempotency_key: str | None
    details: dict[str, Any] = field(default_factory=dict)
    synthetic: bool = True