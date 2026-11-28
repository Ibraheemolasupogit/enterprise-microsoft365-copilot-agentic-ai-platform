"""Allowlisted analytical queries over local SQLite and canonical fixtures."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from assessment.engine.report import build_report
from dynamics365.paths import DYNAMICS_DB
from dynamics365.store.database import DynamicsDatabase
from enterprise.paths import CANONICAL_DATASET as ENTERPRISE_CANONICAL
from extensions.observability.metrics import GLOBAL_EXTENSION_METRICS, LatencyTimer
from extensions.paths import DATA_DIR
from intune.inventory.catalogue import DeviceInventoryCatalogue
from salesforce.paths import SF_DB


SCENARIO_NOW = datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc)


@dataclass
class AnalyticalQueryResult:
    query_id: str
    ok: bool
    metrics: list[dict[str, Any]] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    provenance: list[str] = field(default_factory=list)
    missing_data: list[str] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "query_id": self.query_id,
            "ok": self.ok,
            "metrics": self.metrics,
            "rows": self.rows,
            "provenance": self.provenance,
            "missing_data": self.missing_data,
            "reason_codes": self.reason_codes,
            "calculated_at_utc": SCENARIO_NOW.isoformat(),
            "synthetic": True,
        }


class AllowlistedAnalyticalEngine:
    """No ad-hoc SQL — only registered query handlers."""

    def __init__(self, dynamics_db: Path | None = None) -> None:
        self._catalogue = json.loads((DATA_DIR / "query_catalogue.json").read_text(encoding="utf-8"))
        self._queries = {q["query_id"]: q for q in self._catalogue["queries"]}
        self._dynamics_path = dynamics_db or DYNAMICS_DB
        self._handlers: dict[str, Callable[[], AnalyticalQueryResult]] = {
            "Q-SLA-AT-RISK": self._sla_at_risk,
            "Q-ENDPOINT-COMPLIANCE": self._endpoint_compliance,
            "Q-PROCUREMENT-ATTENTION": self._procurement_attention,
            "Q-BUDGET-COMMITMENTS": self._budget_commitments,
            "Q-COPILOT-ROLLOUT-EVIDENCE": self._copilot_rollout_evidence,
            "Q-PARTNER-EXCEPTIONS-OPEN": self._partner_exceptions,
            "Q-SECURITY-INCIDENT-TREND": self._security_incident_trend,
            "Q-WORKORDER-TURNAROUND": self._workorder_turnaround,
            "Q-SERVICE-CASE-PERFORMANCE": self._service_case_performance,
            "Q-INVENTORY-AVAILABILITY": self._inventory_availability,
        }

    def execute(self, query_id: str) -> AnalyticalQueryResult:
        if query_id not in self._handlers:
            GLOBAL_EXTENSION_METRICS.record_abstention()
            return AnalyticalQueryResult(query_id, False, reason_codes=["UNSUPPORTED_QUERY"])
        with LatencyTimer() as timer:
            result = self._handlers[query_id]()
        if result.ok:
            GLOBAL_EXTENSION_METRICS.record_analytical_success(timer.elapsed_ms)
        from extensions.fabric.temporal_enforcement import apply_temporal_contract

        enforced = apply_temporal_contract(result)
        if enforced.get("reason_codes"):
            result.reason_codes = list(enforced["reason_codes"])
            result.ok = bool(enforced.get("ok", result.ok))
        result._temporal_payload = enforced  # type: ignore[attr-defined]
        return result

    def _sla_at_risk(self) -> AnalyticalQueryResult:
        prov = ["dynamics365/runtime/dynamics_store.db"]
        if not self._dynamics_path.exists():
            return AnalyticalQueryResult(
                "Q-SLA-AT-RISK",
                True,
                metrics=[{"metric_id": "METRIC-SLA-AT-RISK-COUNT", "value": None, "unit": "count"}],
                missing_data=["dynamics_store_not_initialised"],
                provenance=prov,
            )
        conn = sqlite3.connect(self._dynamics_path)
        conn.row_factory = sqlite3.Row
        horizon = SCENARIO_NOW.isoformat()
        rows = conn.execute(
            """
            SELECT case_id, status, priority, sla_due_at_utc
            FROM d365_case
            WHERE status NOT IN ('resolved', 'cancelled')
              AND sla_due_at_utc IS NOT NULL
              AND sla_due_at_utc <= ?
            """,
            (horizon,),
        ).fetchall()
        conn.close()
        data = [dict(r) for r in rows]
        return AnalyticalQueryResult(
            "Q-SLA-AT-RISK",
            True,
            metrics=[{"metric_id": "METRIC-SLA-AT-RISK-COUNT", "value": len(data), "unit": "count"}],
            rows=data,
            provenance=prov,
        )

    def _endpoint_compliance(self) -> AnalyticalQueryResult:
        prov = ["enterprise/output/canonical_dataset.json"]
        catalogue = DeviceInventoryCatalogue()
        devices = catalogue.list_managed_devices()
        compliant = 0
        evaluated = 0
        rows: list[dict[str, Any]] = []
        for d in devices:
            if d.management_state != "managed":
                continue
            evaluated += 1
            state = catalogue.effective_compliance_for_ca("STAFF-SYN-00007", d.device_id)
            is_compliant = state in ("compliant", "grace_period")
            if is_compliant:
                compliant += 1
            rows.append({"device_id": d.device_id, "compliance_state": state})
        pct = round((compliant / evaluated) * 100, 2) if evaluated else None
        return AnalyticalQueryResult(
            "Q-ENDPOINT-COMPLIANCE",
            True,
            metrics=[
                {
                    "metric_id": "METRIC-ENDPOINT-COMPLIANT-PCT",
                    "value": pct,
                    "unit": "percent",
                    "numerator": compliant,
                    "denominator": evaluated,
                    "source": "simulated_local",
                }
            ],
            rows=rows,
            provenance=prov,
        )

    def _procurement_attention(self) -> AnalyticalQueryResult:
        prov = ["dynamics365/runtime/dynamics_store.db"]
        if not self._dynamics_path.exists():
            return AnalyticalQueryResult(
                "Q-PROCUREMENT-ATTENTION",
                True,
                metrics=[{"metric_id": "METRIC-PROCUREMENT-PENDING-VALUE-GBP", "value": None, "unit": "GBP"}],
                missing_data=["dynamics_store_not_initialised"],
                provenance=prov,
            )
        conn = sqlite3.connect(self._dynamics_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT po_id, status, amount_minor_gbp
            FROM d365_procurement_order
            WHERE status IN ('pending_approval', 'submitted', 'awaiting_receipt')
            """
        ).fetchall()
        conn.close()
        total_minor = sum(int(r["amount_minor_gbp"]) for r in rows)
        return AnalyticalQueryResult(
            "Q-PROCUREMENT-ATTENTION",
            True,
            metrics=[
                {
                    "metric_id": "METRIC-PROCUREMENT-PENDING-VALUE-GBP",
                    "value": round(total_minor / 100, 2),
                    "unit": "GBP",
                }
            ],
            rows=[dict(r) for r in rows],
            provenance=prov,
        )

    def _budget_commitments(self) -> AnalyticalQueryResult:
        prov = ["dynamics365/runtime/dynamics_store.db"]
        if not self._dynamics_path.exists():
            return AnalyticalQueryResult("Q-BUDGET-COMMITMENTS", True, missing_data=["dynamics_store_not_initialised"], provenance=prov)
        conn = sqlite3.connect(self._dynamics_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT cost_centre_id, annual_budget_minor_gbp, committed_minor_gbp FROM d365_finance_budget_line"
        ).fetchall()
        conn.close()
        if not rows:
            return AnalyticalQueryResult(
                "Q-BUDGET-COMMITMENTS",
                True,
                metrics=[{"metric_id": "METRIC-BUDGET-COMMITTED-PCT", "value": None, "unit": "percent"}],
                missing_data=["no_budget_rows_seeded"],
                provenance=prov,
            )
        annual = sum(int(r["annual_budget_minor_gbp"]) for r in rows)
        committed = sum(int(r["committed_minor_gbp"]) for r in rows)
        pct = round((committed / annual) * 100, 2) if annual else None
        return AnalyticalQueryResult(
            "Q-BUDGET-COMMITMENTS",
            True,
            metrics=[{"metric_id": "METRIC-BUDGET-COMMITTED-PCT", "value": pct, "unit": "percent"}],
            rows=[dict(r) for r in rows],
            provenance=prov,
        )

    def _copilot_rollout_evidence(self) -> AnalyticalQueryResult:
        prov = ["assessment/output/current_state_assessment.json"]
        report = build_report()
        blockers = report["copilot_readiness"]["blockers"]["blocker_count"]
        gate = report["copilot_readiness"]["readiness_gate_passed"]
        return AnalyticalQueryResult(
            "Q-COPILOT-ROLLOUT-EVIDENCE",
            True,
            metrics=[{"metric_id": "METRIC-COPILOT-GATE-BLOCKERS", "value": blockers, "unit": "count"}],
            rows=[{"readiness_gate_passed": gate, "maturity_score": report["maturity"]["overall_maturity_score"]}],
            provenance=prov,
        )

    def _partner_exceptions(self) -> AnalyticalQueryResult:
        prov = ["salesforce/runtime/salesforce_store.db"]
        if not SF_DB.exists():
            return AnalyticalQueryResult(
                "Q-PARTNER-EXCEPTIONS-OPEN",
                True,
                metrics=[{"metric_id": "METRIC-PARTNER-EXCEPTION-COUNT", "value": None, "unit": "count"}],
                missing_data=["salesforce_store_not_initialised"],
                provenance=prov,
            )
        conn = sqlite3.connect(SF_DB)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT external_case_id, status, sf_account_id AS partner_org_id
            FROM sf_case
            WHERE status IN ('New', 'pending_ack', 'Escalated')
            """
        ).fetchall()
        conn.close()
        return AnalyticalQueryResult(
            "Q-PARTNER-EXCEPTIONS-OPEN",
            True,
            metrics=[{"metric_id": "METRIC-PARTNER-EXCEPTION-COUNT", "value": len(rows), "unit": "count"}],
            rows=[dict(r) for r in rows],
            provenance=prov,
        )

    def _security_incident_trend(self) -> AnalyticalQueryResult:
        prov = ["enterprise/output/canonical_dataset.json"]
        dataset = json.loads(ENTERPRISE_CANONICAL.read_text(encoding="utf-8"))
        incidents = dataset.get("service_operations", {}).get("security_incidents", [])
        open_incidents = [i for i in incidents if i.get("status") in ("open", "investigating")]
        return AnalyticalQueryResult(
            "Q-SECURITY-INCIDENT-TREND",
            True,
            metrics=[{"metric_id": "METRIC-OPEN-SECURITY-INCIDENTS", "value": len(open_incidents), "unit": "count"}],
            rows=[{"incident_id": i.get("incident_id"), "status": i.get("status")} for i in open_incidents],
            provenance=prov,
        )

    def _workorder_turnaround(self) -> AnalyticalQueryResult:
        prov = ["dynamics365/runtime/dynamics_store.db"]
        if not self._dynamics_path.exists():
            return AnalyticalQueryResult("Q-WORKORDER-TURNAROUND", True, missing_data=["dynamics_store_not_initialised"], provenance=prov)
        conn = sqlite3.connect(self._dynamics_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT work_order_id, created_at_utc, completed_at_utc
            FROM d365_workorder
            WHERE completed_at_utc IS NOT NULL
            """
        ).fetchall()
        conn.close()
        if not rows:
            return AnalyticalQueryResult(
                "Q-WORKORDER-TURNAROUND",
                True,
                metrics=[{"metric_id": "METRIC-WORKORDER-AVG-HOURS", "value": None, "unit": "hours"}],
                missing_data=["no_completed_workorders"],
                provenance=prov,
            )
        hours: list[float] = []
        for r in rows:
            start = datetime.fromisoformat(str(r["created_at_utc"]).replace("Z", "+00:00"))
            end = datetime.fromisoformat(str(r["completed_at_utc"]).replace("Z", "+00:00"))
            hours.append((end - start).total_seconds() / 3600)
        avg = round(sum(hours) / len(hours), 2)
        return AnalyticalQueryResult(
            "Q-WORKORDER-TURNAROUND",
            True,
            metrics=[{"metric_id": "METRIC-WORKORDER-AVG-HOURS", "value": avg, "unit": "hours"}],
            provenance=prov,
        )

    def _inventory_availability(self) -> AnalyticalQueryResult:
        prov = ["dynamics365/runtime/dynamics_store.db", "dynamics365/data/inventory_catalog.json"]
        if not self._dynamics_path.exists():
            return AnalyticalQueryResult(
                "Q-INVENTORY-AVAILABILITY",
                True,
                metrics=[{"metric_id": "METRIC-INVENTORY-UNAVAILABLE-COUNT", "value": None, "unit": "count"}],
                missing_data=["dynamics_store_not_initialised"],
                provenance=prov,
            )
        conn = sqlite3.connect(self._dynamics_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT item_id, display_name, quantity_on_hand, reorder_level
            FROM d365_inventory_item
            WHERE quantity_on_hand <= reorder_level
            """
        ).fetchall()
        conn.close()
        return AnalyticalQueryResult(
            "Q-INVENTORY-AVAILABILITY",
            True,
            metrics=[
                {
                    "metric_id": "METRIC-INVENTORY-UNAVAILABLE-COUNT",
                    "value": len(rows),
                    "unit": "count",
                    "numerator": len(rows),
                    "denominator": "items_at_or_below_reorder",
                    "source": "simulated_local",
                }
            ],
            rows=[dict(r) for r in rows],
            provenance=prov,
        )

    def _service_case_performance(self) -> AnalyticalQueryResult:
        prov = ["enterprise/output/canonical_dataset.json", "dynamics365/runtime/dynamics_store.db"]
        dataset = json.loads(ENTERPRISE_CANONICAL.read_text(encoding="utf-8"))
        cases = dataset.get("service_operations", {}).get("service_cases", [])
        active = [c for c in cases if c.get("status") in ("active", "in_progress")]
        local_count = None
        if self._dynamics_path.exists():
            conn = sqlite3.connect(self._dynamics_path)
            local_count = conn.execute(
                "SELECT COUNT(*) FROM d365_case WHERE status NOT IN ('resolved', 'cancelled')"
            ).fetchone()[0]
            conn.close()
        metrics = [
            {
                "metric_id": "METRIC-ACTIVE-CASE-COUNT",
                "value": len(active),
                "unit": "count",
                "source": "canonical_baseline",
            }
        ]
        if local_count is not None:
            metrics.append(
                {
                    "metric_id": "METRIC-ACTIVE-CASE-COUNT-LOCAL",
                    "value": local_count,
                    "unit": "count",
                    "source": "simulated_local",
                }
            )
        return AnalyticalQueryResult(
            "Q-SERVICE-CASE-PERFORMANCE",
            True,
            metrics=metrics,
            provenance=prov,
        )

    def reject_raw_sql(self, sql: str) -> AnalyticalQueryResult:
        GLOBAL_EXTENSION_METRICS.record_analytical_denied()
        return AnalyticalQueryResult("RAW-SQL", False, reason_codes=["RAW_SQL_PROHIBITED", "QUERY_INJECTION_PREVENTION"])