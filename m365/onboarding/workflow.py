"""Scenario A — employee onboarding (plan vs simulated execute)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from m365.graph.client import GraphClient
from m365.graph.contracts import GraphRequest
from m365.graph.errors import GraphError, GraphErrorKind
from m365.licensing.engine import LicenceDecisionEngine
from m365.paths import CANONICAL_DATASET
from m365.simulation.state import SimulationState

FORBIDDEN_ADMIN_ROLES = {"Global Administrator", "Privileged Role Administrator"}

ROLE_GROUP_MAP = {
    "DEPT-SYN-01": ["GRP-SYN-M365-ALL-STAFF"],
    "DEPT-SYN-02": ["GRP-SYN-M365-ALL-STAFF", "GRP-SYN-FIELD-ENG"],
    "DEPT-SYN-03": ["GRP-SYN-M365-ALL-STAFF"],
    "DEPT-SYN-08": ["GRP-SYN-IG-REVIEW"],
}


@dataclass
class OnboardingPlan:
    request_id: str
    employee_id: str
    site_id: str
    department_id: str
    groups: list[str]
    licence_sku: str | None
    usage_location: str
    teams_workspaces: list[str]
    device_request: bool
    approval_required: bool
    dry_run: bool
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "employee_id": self.employee_id,
            "site_id": self.site_id,
            "department_id": self.department_id,
            "groups": self.groups,
            "licence_sku": self.licence_sku,
            "usage_location": self.usage_location,
            "teams_workspaces": self.teams_workspaces,
            "device_request": self.device_request,
            "approval_required": self.approval_required,
            "dry_run": self.dry_run,
            "warnings": self.warnings,
            "errors": self.errors,
            "privileged_role_blocked": True,
        }


class OnboardingWorkflow:
    def __init__(self, dataset: dict[str, Any] | None = None) -> None:
        if dataset is None:
            dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dataset = dataset
        self._graph = GraphClient(mode="mock")
        self._licence_engine = LicenceDecisionEngine(dataset)
        self._sim = SimulationState()

    def plan(
        self,
        *,
        request_id: str,
        employee_id: str,
        hr_approved: bool = True,
        requested_admin_role: str | None = None,
        dry_run: bool = True,
    ) -> OnboardingPlan:
        employees = {e["employee_id"]: e for e in self._dataset["organisation"]["employees"]}
        sites = {s["site_id"] for s in self._dataset["organisation"]["sites"]}
        emp = employees.get(employee_id)
        plan = OnboardingPlan(
            request_id=request_id,
            employee_id=employee_id,
            site_id="",
            department_id="",
            groups=[],
            licence_sku=None,
            usage_location="GB",
            teams_workspaces=["TEAM-SYN-OPS"],
            device_request=True,
            approval_required=not hr_approved,
            dry_run=dry_run,
        )
        if not emp:
            plan.errors.append("employee not found")
            return plan
        if not hr_approved:
            plan.errors.append("missing HR approval")
            return plan
        if requested_admin_role in FORBIDDEN_ADMIN_ROLES:
            plan.errors.append("privileged administrative role rejected for standard onboarding")
            return plan

        if emp["site_id"] not in sites:
            plan.errors.append("invalid site")
            return plan

        # Duplicate identity detection
        entra_users = self._dataset["identity"]["entra_users"]
        upn_candidates = [u for u in entra_users if u["employee_id"] == employee_id]
        if not upn_candidates:
            plan.warnings.append("no entra user yet — provisioning required")
        elif len(upn_candidates) > 1:
            plan.errors.append("duplicate identity detected")

        plan.site_id = emp["site_id"]
        plan.department_id = emp["department_id"]
        plan.groups = list(ROLE_GROUP_MAP.get(emp["department_id"], ["GRP-SYN-M365-ALL-STAFF"]))
        if emp["department_id"] == "DEPT-SYN-08":
            plan.warnings.append("IG department requires additional approval")

        decision = self._licence_engine.assess(employee_id)
        if not decision.capacity_available:
            plan.errors.append("insufficient licence capacity")
        plan.licence_sku = decision.eligible_sku
        plan.approval_required = decision.requires_approval
        if decision.copilot_assign:
            plan.warnings.append("copilot assignment not allowed in M5")
        plan.warnings.extend(decision.reasons)

        group_ids = {g["group_id"] for g in self._dataset["identity"]["entra_groups"]}
        invalid = [g for g in plan.groups if g not in group_ids]
        if invalid:
            plan.errors.append(f"unknown groups: {', '.join(invalid)}")
        for gid in plan.groups:
            if gid in group_ids:
                resp = self._graph.request(
                    GraphRequest(endpoint_key="group_members", path_params={"id": gid})
                )
                if not isinstance(resp.data, dict):
                    plan.warnings.append(f"could not validate membership for {gid}")

        return plan

    def execute_simulated(self, plan: OnboardingPlan, *, idempotency_key: str) -> dict[str, Any]:
        if plan.errors:
            raise GraphError(GraphErrorKind.VALIDATION, "cannot execute plan with errors")
        if plan.dry_run:
            return {"status": "dry_run_only", "plan": plan.to_dict()}
        if self._sim.has_provision(idempotency_key):
            return {"status": "idempotent_replay", "idempotency_key": idempotency_key}

        evidence = {
            "idempotency_key": idempotency_key,
            "correlation_id": str(uuid.uuid4()),
            "employee_id": plan.employee_id,
            "groups_assigned": plan.groups,
            "licence_sku": plan.licence_sku,
            "simulated": True,
            "canonical_dataset_mutated": False,
        }
        self._sim.record_provision(evidence)
        return {"status": "simulated_executed", "evidence": evidence}