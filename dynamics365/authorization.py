"""Local equivalents of Dynamics 365 table permissions and row-level access."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from dynamics365.paths import DATA_DIR

Operation = Literal["read", "create", "update", "approve", "execute", "reserve", "commit"]

D365_TABLES = (
    "d365_case",
    "d365_workorder",
    "d365_inventory_item",
    "d365_inventory_reservation",
    "d365_procurement_order",
    "d365_finance_budget_line",
    "d365_finance_invoice_match",
)


@dataclass
class RowAccessDecision:
    permitted: bool
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"permitted": self.permitted, "reason_codes": self.reason_codes}


class DynamicsAuthorizationEngine:
    def __init__(self, roles_path: Path | None = None) -> None:
        path = roles_path or (DATA_DIR / "security_roles.json")
        self._config = json.loads(path.read_text(encoding="utf-8"))
        self._roles = {r["role_logical_name"]: r for r in self._config["security_roles"]}

    def authorize(
        self,
        *,
        role_logical_name: str,
        table_logical_name: str,
        operation: Operation,
        actor_employee_id: str,
        owner_employee_id: str | None,
        business_unit_id: str | None,
        actor_business_unit_id: str | None,
        initiating_user_employee_id: str | None = None,
        connector_identity: bool = False,
    ) -> RowAccessDecision:
        if connector_identity and initiating_user_employee_id is None:
            return RowAccessDecision(False, ["CONNECTOR_REQUIRES_INITIATING_USER"])
        if connector_identity and actor_employee_id != initiating_user_employee_id:
            return RowAccessDecision(False, ["CONNECTOR_CANNOT_ESCALATE_ACTOR"])

        role = self._roles.get(role_logical_name)
        if not role:
            return RowAccessDecision(False, ["UNKNOWN_SECURITY_ROLE"])

        table_perm = role.get("table_permissions", {}).get(table_logical_name)
        if not table_perm or operation not in table_perm.get("allowed_operations", []):
            return RowAccessDecision(False, ["TABLE_OPERATION_DENIED"])

        scope = table_perm.get("access_scope", "organisation")
        if scope == "user" and owner_employee_id and owner_employee_id != actor_employee_id:
            return RowAccessDecision(False, ["ROW_OWNER_DENIED"])
        if scope == "business_unit":
            if business_unit_id and actor_business_unit_id and business_unit_id != actor_business_unit_id:
                return RowAccessDecision(False, ["BUSINESS_UNIT_DENIED"])

        sensitive = table_perm.get("sensitive_fields", [])
        if operation in ("read", "update") and sensitive and role_logical_name.endswith("_reader"):
            return RowAccessDecision(False, ["SENSITIVE_FIELD_ROLE_RESTRICTED"])

        return RowAccessDecision(True, ["AUTHORIZED"])