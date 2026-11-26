"""M14 transaction-integrity regression — concurrency, rollback, finance match."""

from __future__ import annotations

import concurrent.futures
import json
import tempfile
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.finance import FinanceService
from dynamics365.inventory import InventoryService
from dynamics365.paths import DATA_DIR
from dynamics365.procurement import ProcurementService
from dynamics365.store.database import DynamicsDatabase

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


def _seeded_db(path: Path) -> DynamicsDatabase:
    db = DynamicsDatabase(path)
    catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
    budgets = json.loads((DATA_DIR / "finance_budgets.json").read_text(encoding="utf-8"))
    db.seed_inventory_from_catalog(catalog["items"])
    db.seed_finance_budgets(budgets["budget_lines"])
    return db


def _create_case(db: DynamicsDatabase, source_event: str, correlation: str) -> str:
    svc = CustomerServiceCaseService(db)
    result = svc.create_case_from_m13(
        source_event_id=source_event,
        title="Integrity case",
        category="endpoint_management",
        device_id="DEV-SYN-00007",
        requester_employee_id="STAFF-SYN-00007",
        owner_employee_id="STAFF-SYN-00007",
        business_unit_id="BU-SYN-CLINICAL",
        correlation_id=correlation,
        actor_role="d365_integration",
        actor_employee_id="STAFF-SYN-00005",
        actor_business_unit_id="BU-SYN-IT",
    )
    assert result.case_id
    return result.case_id


class M14BaselineRegressionTests(unittest.TestCase):
    def test_m2_gate_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


class M14TransactionIntegrityTests(unittest.TestCase):
    def test_concurrent_inventory_reservation_single_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_db(path)
            with db.transaction() as conn:
                conn.execute(
                    "UPDATE d365_inventory_item SET quantity_on_hand = 1 WHERE item_id = ?",
                    ("INV-SYN-BATTERY-07",),
                )
            case_a = _create_case(db, "EVT-CONC-A", "CORR-CONC-1")
            case_b = _create_case(db, "EVT-CONC-B", "CORR-CONC-2")
            inv = InventoryService(db)
            targets = [case_a, case_b]

            def reserve_once(case_id: str) -> str:
                r = inv.reserve_for_case(
                    item_id="INV-SYN-BATTERY-07",
                    quantity=1,
                    case_id=case_id,
                    correlation_id="CORR-CONC-1",
                    actor_role="d365_field_engineer",
                    actor_employee_id="STAFF-SYN-00005",
                )
                return r.status

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                statuses = list(pool.map(reserve_once, targets))

            self.assertEqual(sum(1 for s in statuses if s == "success"), 1)
            self.assertTrue(any(s in ("failed", "stock_unavailable") for s in statuses))

    def test_case_insert_rollback_on_injected_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_db(path)
            svc = CustomerServiceCaseService(db)
            with self.assertRaises(RuntimeError):
                svc.create_case_from_m13(
                    source_event_id="EVT-ROLL-1",
                    title="Rollback",
                    category="general",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                    owner_employee_id="STAFF-SYN-00007",
                    business_unit_id="BU-SYN-CLINICAL",
                    correlation_id="CORR-ROLL",
                    actor_role="d365_integration",
                    actor_employee_id="STAFF-SYN-00005",
                    actor_business_unit_id="BU-SYN-IT",
                    _test_inject_failure_after_insert=True,
                )
            self.assertEqual(db.count_rows("d365_case"), 0)
            self.assertEqual(db.count_rows("d365_integration_consumption"), 0)

    def test_finance_invoice_match_requires_exact_amount(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_db(path)
            case_id = _create_case(db, "EVT-FIN-1", "CORR-FIN")
            proc = ProcurementService(db)
            fin = FinanceService(db)
            po = proc.create_po_for_case(
                case_id=case_id,
                item_id="INV-SYN-MOTHERBOARD-07",
                quantity=1,
                cost_centre_id="CC-SYN-4401",
                correlation_id="CORR-FIN",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
                require_m13_evidence=False,
            )
            self.assertEqual(po.status, "success")
            commit = fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=po.amount_minor_gbp,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
            )
            self.assertEqual(commit.status, "success")
            bad = fin.match_invoice_to_po(
                po_id=po.po_id,
                amount_minor_gbp=po.amount_minor_gbp + 1,
                correlation_id="CORR-FIN",
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
            )
            self.assertEqual(bad.status, "failed")
            self.assertIn("INVOICE_AMOUNT_MISMATCH", bad.reason_codes)
            good = fin.match_invoice_to_po(
                po_id=po.po_id,
                amount_minor_gbp=po.amount_minor_gbp,
                correlation_id="CORR-FIN",
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
            )
            self.assertEqual(good.status, "success")

    def test_insufficient_budget_blocks_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_db(path)
            fin = FinanceService(db)
            result = fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=999_999_999,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
            )
            self.assertEqual(result.status, "failed")
            self.assertIn("BUDGET_EXCEEDED", result.reason_codes)


if __name__ == "__main__":
    unittest.main()