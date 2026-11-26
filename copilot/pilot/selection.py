"""Deterministic pilot participant selection from NOVA canonical employees."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.contracts import ParticipantAssessment
from copilot.paths import CANONICAL_DATASET, DATA_DIR
from intune.compliance.engine import CompliancePolicyEngine
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.integration.entra import EntraIntuneIntegration
from sharepoint.oversharing.engine import OversharingAssessmentEngine


def _dept_name_map(dataset: dict[str, Any]) -> dict[str, str]:
    return {d["department_id"]: d["name"] for d in dataset["organisation"]["departments"]}


def _licence_by_employee(dataset: dict[str, Any]) -> dict[str, dict[str, Any]]:
    entra_by_emp = {u["employee_id"]: u for u in dataset["identity"]["entra_users"]}
    out: dict[str, dict[str, Any]] = {}
    for lic in dataset["identity"]["licence_assignments"]:
        entra_id = lic["entra_object_id_synthetic"]
        emp_id = next(
            (eid for eid, u in entra_by_emp.items() if u["entra_object_id_synthetic"] == entra_id),
            None,
        )
        if emp_id:
            out[emp_id] = lic
    return out


def _device_for_employee(catalogue: DeviceInventoryCatalogue, employee_id: str) -> str | None:
    for dev in catalogue.list_managed_devices():
        if dev.employee_id == employee_id:
            return dev.device_id
    return None


class PilotSelectionEngine:
    def __init__(self, data_dir: Path | None = None) -> None:
        data_dir = data_dir or DATA_DIR
        self._categories = json.loads((data_dir / "pilot_persona_categories.json").read_text(encoding="utf-8"))
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dept_names = _dept_name_map(self._dataset)
        self._licences = _licence_by_employee(self._dataset)
        self._m2 = build_report()
        self._compliance = CompliancePolicyEngine()
        self._catalogue = DeviceInventoryCatalogue()
        self._entra_intune = EntraIntuneIntegration()
        self._oversharing = OversharingAssessmentEngine()

    def _match_employee(self, cat: dict[str, Any], employees: list[dict[str, Any]], used: set[str]) -> dict[str, Any] | None:
        match = cat["match"]
        persona_ids = set(match.get("persona_ids") or [])
        dept_names = set(match.get("department_names") or [])
        exclude_personas = set(match.get("exclude_persona_ids") or [])

        for emp in employees:
            eid = emp["employee_id"]
            if eid in used:
                continue
            if persona_ids and emp.get("persona_id") in persona_ids:
                return emp
        for emp in employees:
            eid = emp["employee_id"]
            if eid in used:
                continue
            dept = self._dept_names.get(emp["department_id"], "")
            if dept_names and dept in dept_names:
                if emp.get("persona_id") in exclude_personas:
                    continue
                return emp
        return None

    def _evaluate_participant(
        self,
        emp: dict[str, Any],
        category_id: str,
        *,
        deployment_gates_resolved: bool = False,
    ) -> ParticipantAssessment:
        reasons: list[str] = []
        eid = emp["employee_id"]
        lic = self._licences.get(eid, {})
        gate_passed = self._m2["copilot_readiness"]["readiness_gate_passed"]
        effective_gate = gate_passed or deployment_gates_resolved

        copilot_eligible = bool(lic.get("copilot_eligible"))
        if not copilot_eligible:
            reasons.append("COPILOT_LICENCE_NOT_ELIGIBLE")
        if lic.get("copilot_assigned"):
            reasons.append("ALREADY_ASSIGNED")
        else:
            reasons.append("COPILOT_LICENCE_NOT_ASSIGNED")

        device_id = _device_for_employee(self._catalogue, eid)
        endpoint_ok = False
        access_ok = False
        if device_id:
            assessment = self._compliance.assess(device_id)
            endpoint_ok = assessment.overall_state == "compliant"
            entra_user = next(
                (u for u in self._dataset["identity"]["entra_users"] if u["employee_id"] == eid),
                None,
            )
            if entra_user:
                access = self._entra_intune.evaluate_access(
                    identity_id=entra_user["entra_object_id_synthetic"],
                    employee_id=eid,
                    device_id=device_id,
                )
                access_ok = access.ca_decision == "allow"
        else:
            reasons.append("NO_MANAGED_DEVICE")

        if not endpoint_ok:
            reasons.append("ENDPOINT_NON_COMPLIANT")
        if not access_ok:
            reasons.append("IDENTITY_ACCESS_NOT_ALIGNED")

        overshare = self._oversharing.run_assessment()["finding_count"]
        if overshare > 0:
            reasons.append("OVERSHARING_FINDINGS_OPEN")

        if not effective_gate:
            reasons.append("DEPLOYMENT_GATE_FAILED")

        training_ready = emp.get("persona_id") is not None
        if not training_ready:
            reasons.append("TRAINING_READINESS_UNKNOWN")

        eligible = (
            copilot_eligible
            and endpoint_ok
            and access_ok
            and training_ready
            and overshare == 0
            and effective_gate
            and not lic.get("copilot_assigned")
        )
        authorised = eligible and gate_passed

        if not gate_passed:
            authorised = False
            if "LIVE_AUTHORISATION_BLOCKED" not in reasons:
                reasons.append("LIVE_AUTHORISATION_BLOCKED")

        checks = {
            "copilot_eligible": copilot_eligible,
            "endpoint_compliant": endpoint_ok,
            "identity_access_allow": access_ok,
            "training_ready": training_ready,
            "deployment_gate_passed": gate_passed,
            "hypothetical_gates_resolved": deployment_gates_resolved,
            "device_id": device_id,
        }

        return ParticipantAssessment(
            employee_id=eid,
            category_id=category_id,
            proposed=True,
            eligible=eligible,
            authorised=authorised,
            reasons=sorted(set(reasons)),
            checks=checks,
        )

    def select(self, *, deployment_gates_resolved: bool = False) -> dict[str, Any]:
        employees = sorted(
            [e for e in self._dataset["organisation"]["employees"] if e.get("employment_status") == "active"],
            key=lambda e: e["employee_id"],
        )
        used: set[str] = set()
        proposed: list[ParticipantAssessment] = []

        for cat in self._categories["categories"]:
            emp = self._match_employee(cat, employees, used)
            if not emp:
                continue
            used.add(emp["employee_id"])
            proposed.append(
                self._evaluate_participant(emp, cat["id"], deployment_gates_resolved=deployment_gates_resolved)
            )

        eligible = [p for p in proposed if p.eligible]
        authorised = [p for p in proposed if p.authorised]

        gate_passed = self._m2["copilot_readiness"]["readiness_gate_passed"]

        return {
            "synthetic": True,
            "hypothetical": deployment_gates_resolved,
            "disclaimer": "Authorised live participants remain empty while M2 gate fails.",
            "deployment_gate_passed": gate_passed,
            "proposed_candidates": [p.to_dict() for p in proposed],
            "eligible_candidates": [p.to_dict() for p in eligible],
            "authorised_participants": [p.to_dict() for p in authorised],
            "category_coverage": [c["id"] for c in self._categories["categories"]],
            "categories_represented": sorted({p.category_id for p in proposed}),
        }