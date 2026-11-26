"""Deterministic executive KPI calculations for Scenario D."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from copilot.paths import CANONICAL_DATASET, DATA_DIR


SCENARIO_NOW = "2026-11-15T12:00:00+00:00"


@dataclass
class KpiValue:
    kpi_id: str
    name: str
    value: float | int | None
    unit: str
    formula: str
    source_refs: list[str] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kpi_id": self.kpi_id,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "formula": self.formula,
            "source_refs": self.source_refs,
            "missing_evidence": self.missing_evidence,
        }


class ExecutiveKpiCalculator:
    """Numerical results from canonical M4 records — not generative estimates."""

    def __init__(self) -> None:
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._fixtures = json.loads((DATA_DIR / "workplace_fixtures.json").read_text(encoding="utf-8"))
        self._now = datetime.fromisoformat(SCENARIO_NOW.replace("Z", "+00:00"))

    def calculate_all(self) -> dict[str, Any]:
        ops = self._dataset["service_operations"]
        scf = self._dataset["supply_chain_finance"]
        kpis = [
            self._active_service_cases(ops),
            self._open_security_incidents(ops),
            self._pending_approvals(scf),
            self._pending_po_value_gbp(scf),
            self._requisition_quantity(scf),
            self._stock_on_hand(scf),
            self._sla_hours_at_risk(ops),
            self._open_escalations(ops),
        ]
        missing = sorted({m for k in kpis for m in k.missing_evidence})
        return {
            "scenario_now_utc": SCENARIO_NOW,
            "report_pack_id": ops["executive_reporting"][0]["report_pack_id"],
            "kpis": [k.to_dict() for k in kpis],
            "aggregate_missing_evidence": missing,
            "synthetic": True,
            "live_copilot_executed": False,
        }

    def _active_service_cases(self, ops: dict[str, Any]) -> KpiValue:
        cases = ops.get("service_cases", [])
        active = [c for c in cases if c.get("status") in ("active", "in_progress")]
        return KpiValue(
            "KPI-ACTIVE-CASES",
            "Active service cases",
            len(active),
            "count",
            "count(service_cases where status in active,in_progress)",
            [c["case_id"] for c in active],
        )

    def _open_security_incidents(self, ops: dict[str, Any]) -> KpiValue:
        incidents = ops.get("security_incidents", [])
        open_ = [i for i in incidents if i.get("status") not in ("closed", "resolved")]
        return KpiValue(
            "KPI-OPEN-INCIDENTS",
            "Open security incidents",
            len(open_),
            "count",
            "count(security_incidents where status not closed)",
            [i["case_id"] for i in open_],
        )

    def _pending_approvals(self, scf: dict[str, Any]) -> KpiValue:
        pending = [a for a in scf.get("approval_requests", []) if a.get("status") == "pending"]
        return KpiValue(
            "KPI-PENDING-APPROVALS",
            "Pending approval requests",
            len(pending),
            "count",
            "count(approval_requests where status=pending)",
            [a["approval_id"] for a in pending],
        )

    def _pending_po_value_gbp(self, scf: dict[str, Any]) -> KpiValue:
        pos = [p for p in scf.get("purchase_orders", []) if p.get("status") == "pending_approval"]
        total = sum(float(p.get("amount_gbp", 0)) for p in pos)
        return KpiValue(
            "KPI-PENDING-PO-GBP",
            "Pending purchase order value",
            round(total, 2),
            "GBP",
            "sum(purchase_orders.amount_gbp where status=pending_approval)",
            [p["po_id"] for p in pos],
        )

    def _requisition_quantity(self, scf: dict[str, Any]) -> KpiValue:
        reqs = scf.get("purchase_requisitions", [])
        qty = sum(int(r.get("quantity", 0)) for r in reqs if r.get("status") == "submitted")
        return KpiValue(
            "KPI-REQ-QTY",
            "Submitted requisition quantity (units)",
            qty,
            "units",
            "sum(purchase_requisitions.quantity where status=submitted)",
            [r["requisition_id"] for r in reqs if r.get("status") == "submitted"],
        )

    def _stock_on_hand(self, scf: dict[str, Any]) -> KpiValue:
        levels = scf.get("stock_levels", [])
        qty = sum(int(s.get("quantity", 0)) for s in levels)
        missing: list[str] = []
        if not scf.get("supplier_invoices"):
            missing.append("SUPPLIER_INVOICE_HISTORY_EMPTY")
        return KpiValue(
            "KPI-STOCK-QTY",
            "Stock on hand (all items)",
            qty,
            "units",
            "sum(stock_levels.quantity)",
            [s["stock_id"] for s in levels],
            missing,
        )

    def _sla_hours_at_risk(self, ops: dict[str, Any]) -> KpiValue:
        sla_by_id = {s["sla_id"]: s for s in ops.get("sla_definitions", [])}
        at_risk = 0
        refs: list[str] = []
        for case in ops.get("service_cases", []):
            if case.get("status") not in ("active", "in_progress"):
                continue
            queue = next((q for q in ops.get("service_queues", []) if q["queue_id"] == case["queue_id"]), None)
            if not queue:
                continue
            sla = sla_by_id.get(queue.get("sla_id"))
            if not sla:
                continue
            opened = datetime.fromisoformat(case["opened_at"].replace("Z", "+00:00"))
            elapsed_h = (self._now - opened).total_seconds() / 3600
            target = float(sla.get("target_hours", 24))
            if elapsed_h >= target * 0.75:
                at_risk += 1
                refs.append(case["case_id"])
        return KpiValue(
            "KPI-SLA-AT-RISK",
            "Cases at SLA risk (>=75% of target elapsed)",
            at_risk,
            "count",
            "count(cases where elapsed_hours >= 0.75 * sla.target_hours)",
            refs,
        )

    def _open_escalations(self, ops: dict[str, Any]) -> KpiValue:
        esc = ops.get("case_escalations", [])
        return KpiValue(
            "KPI-OPEN-ESCALATIONS",
            "Recorded case escalations",
            len(esc),
            "count",
            "count(case_escalations)",
            [e["escalation_id"] for e in esc],
            ["ESCALATION_RESOLUTION_STATUS_NOT_IN_CANONICAL"] if esc else [],
        )