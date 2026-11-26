"""Identity lifecycle — joiner, mover, leaver (simulated, extends M5 patterns)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

from m365.onboarding.workflow import OnboardingWorkflow

from entra.conditional_access.engine import ConditionalAccessEngine, SignInContext
from entra.identity.model import load_identity_catalogue
from entra.paths import CANONICAL_DATASET
from entra.rbac.matrix import RbacMatrix
from entra.simulation.state import EntraSimulationState

LifecycleEvent = Literal["joiner", "mover", "leaver", "guest_expiry", "privilege_revocation"]


@dataclass
class LifecyclePlan:
    event: LifecycleEvent
    subject_employee_id: str
    dry_run: bool
    steps: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event": self.event,
            "subject_employee_id": self.subject_employee_id,
            "dry_run": self.dry_run,
            "steps": self.steps,
            "warnings": self.warnings,
            "errors": self.errors,
            "simulated": True,
            "canonical_dataset_mutated": False,
        }


class IdentityLifecycleWorkflow:
    def __init__(self, dataset: dict[str, Any] | None = None) -> None:
        if dataset is None:
            dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dataset = dataset
        self._onboarding = OnboardingWorkflow(dataset)
        self._ca = ConditionalAccessEngine(dataset=dataset)
        self._rbac = RbacMatrix()
        self._sim = EntraSimulationState()
        self._catalogue = load_identity_catalogue()

    def plan_joiner_validation(self, employee_id: str, *, hr_approved: bool = True) -> LifecyclePlan:
        plan = LifecyclePlan("joiner", employee_id, dry_run=True)
        ob = self._onboarding.plan(
            request_id="AAR-SYN-LIFECYCLE-JOINER",
            employee_id=employee_id,
            hr_approved=hr_approved,
            dry_run=True,
        )
        if ob.errors:
            plan.errors.extend(ob.errors)
            return plan
        entra = next(
            (u for u in self._dataset["identity"]["entra_users"] if u["employee_id"] == employee_id),
            None,
        )
        if entra:
            ctx = SignInContext(
                identity_id=entra["entra_object_id_synthetic"],
                employee_id=employee_id,
                application="microsoft_365",
                application_sensitivity="high",
            )
            ca_result = self._ca.evaluate(ctx)
            plan.steps.append(f"conditional_access_precheck:{ca_result.decision.value}")
            if ca_result.decision.value == "deny":
                plan.warnings.append("joiner would fail CA until controls satisfied")
        plan.steps.extend(["group_assignment_planned", "entitlement_validation", "audit_evidence_stub"])
        return plan

    def plan_mover(
        self,
        employee_id: str,
        *,
        new_department_id: str,
        approval_granted: bool = True,
    ) -> LifecyclePlan:
        plan = LifecyclePlan("mover", employee_id, dry_run=True)
        employees = {e["employee_id"]: e for e in self._dataset["organisation"]["employees"]}
        emp = employees.get(employee_id)
        if not emp:
            plan.errors.append("employee not found")
            return plan
        if not approval_granted:
            plan.errors.append("missing approval for department transfer")
            return plan
        if new_department_id not in {d["department_id"] for d in self._dataset["organisation"]["departments"]}:
            plan.errors.append("invalid department")
            return plan
        plan.steps = [
            "permission_reassessment",
            f"department_change:{emp['department_id']}->{new_department_id}",
            "group_reconciliation",
            "licence_reassessment",
        ]
        if new_department_id == "DEPT-SYN-08":
            plan.warnings.append("IG department increases sensitivity — additional CA may apply")
        return plan

    def plan_leaver(self, employee_id: str, *, hr_approved: bool = True) -> LifecyclePlan:
        plan = LifecyclePlan("leaver", employee_id, dry_run=True)
        if not hr_approved:
            plan.errors.append("missing HR approval")
            return plan
        plan.steps = [
            "disable_account_simulated",
            "revoke_sessions_simulated",
            "remove_group_memberships",
            "remove_licence_assignments",
            "privileged_access_revocation_check",
            "reconciliation_audit",
        ]
        rbac = self._rbac.authorize(
            role_id="ROLE-GLOBAL-ADMIN",
            action="user.disable",
            onboarding=True,
        )
        if rbac.decision.value == "deny":
            plan.steps.append("privileged_onboarding_separation_verified")
        return plan

    def execute_simulated(self, plan: LifecyclePlan, *, idempotency_key: str) -> dict[str, Any]:
        if plan.errors:
            return {"status": "rejected", "errors": plan.errors}
        if self._sim.has_event(idempotency_key):
            return {"status": "idempotent_replay", "idempotency_key": idempotency_key}
        evidence = {
            "idempotency_key": idempotency_key,
            "correlation_id": str(uuid.uuid4()),
            "plan": plan.to_dict(),
            "simulated": True,
            "canonical_dataset_mutated": False,
        }
        self._sim.record_event(evidence)
        return {"status": "simulated_executed", "evidence": evidence}