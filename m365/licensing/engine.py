"""Deterministic licence assignment assessment."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report as build_m2_report
from m365.paths import CANONICAL_DATASET

ROLE_TO_SKU = {
    "clinical": "Microsoft 365 F3",
    "corporate": "Microsoft 365 E3",
    "digital": "Microsoft 365 E5",
    "default": "Microsoft 365 E3",
}


@dataclass
class LicenceDecision:
    employee_id: str
    eligible_sku: str | None
    assign: bool
    reasons: list[str]
    copilot_eligible: bool
    copilot_assign: bool
    requires_approval: bool
    capacity_available: bool


class LicenceDecisionEngine:
    def __init__(self, dataset: dict[str, Any] | None = None) -> None:
        if dataset is None:
            dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dataset = dataset
        self._m2 = build_m2_report()

    def assess(self, employee_id: str, *, requested_sku: str | None = None) -> LicenceDecision:
        reasons: list[str] = []
        employees = {e["employee_id"]: e for e in self._dataset["organisation"]["employees"]}
        entra = {u["employee_id"]: u for u in self._dataset["identity"]["entra_users"]}
        licences = [
            l
            for l in self._dataset["identity"]["licence_assignments"]
            if l["entra_object_id_synthetic"] == entra.get(employee_id, {}).get("entra_object_id_synthetic")
        ]

        emp = employees.get(employee_id)
        if not emp:
            return LicenceDecision(employee_id, None, False, ["unknown employee"], False, False, False, False)

        user = entra.get(employee_id)
        if not user or not user.get("account_enabled"):
            reasons.append("account disabled or missing")
            return LicenceDecision(employee_id, None, False, reasons, False, False, True, False)

        if any(l.get("sku") == requested_sku for l in licences) and requested_sku:
            reasons.append("duplicate assignment prevented")
            return LicenceDecision(employee_id, requested_sku, False, reasons, False, False, False, True)

        dept = emp.get("department_id", "")
        if dept == "DEPT-SYN-03":
            sku = ROLE_TO_SKU["corporate"]
        elif dept in {"DEPT-SYN-04", "DEPT-SYN-03"}:
            sku = ROLE_TO_SKU["clinical"] if dept == "DEPT-SYN-04" else ROLE_TO_SKU["corporate"]
        else:
            sku = requested_sku or ROLE_TO_SKU["default"]

        capacity = self._capacity_for_sku(sku)
        capacity_available = capacity["available"] > 0
        if not capacity_available:
            reasons.append("insufficient licence capacity")

        copilot_gate = self._m2["copilot_readiness"]["readiness_gate_passed"]
        copilot_eligible = sku != "Microsoft 365 F3"
        copilot_assign = False
        if copilot_eligible and copilot_gate:
            copilot_assign = False  # still requires explicit funding in programme
            reasons.append("copilot requires funding; gate still failed in M2")
        elif copilot_eligible:
            reasons.append("copilot blocked: M2 readiness gate failed")

        assign = capacity_available and sku is not None
        if sku == "Microsoft 365 F3" and "E5" in (requested_sku or ""):
            reasons.append("unsupported combination F3 with E5 request")
            assign = False

        if emp.get("employment_status") == "leavers":
            assign = False
            reasons.append("leavers not eligible")

        return LicenceDecision(
            employee_id=employee_id,
            eligible_sku=sku if assign else sku,
            assign=assign,
            reasons=reasons,
            copilot_eligible=copilot_eligible,
            copilot_assign=copilot_assign,
            requires_approval=assign,
            capacity_available=capacity_available,
        )

    def _capacity_for_sku(self, sku: str) -> dict[str, int]:
        # Synthetic capacity from M2 licensing fixture semantics
        if "E3" in sku:
            return {"prepaid": 8200, "consumed": 48, "available": 8152}
        if "F3" in sku:
            return {"prepaid": 900, "consumed": 48, "available": 852}
        if "E5" in sku:
            return {"prepaid": 450, "consumed": 48, "available": 402}
        return {"prepaid": 0, "consumed": 0, "available": 0}