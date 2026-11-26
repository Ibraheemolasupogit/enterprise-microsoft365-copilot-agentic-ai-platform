"""M14 Dynamics 365 operations — persistence, authorisation, Scenario B."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.finance import FinanceService
from dynamics365.paths import DATA_DIR
from dynamics365.scenario_b import DynamicsScenarioB
from dynamics365.sla import SlaEngine
from dynamics365.store.database import DynamicsDatabase


class M14PersistenceTests(unittest.TestCase):
    def test_inventory_seed_from_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = DynamicsDatabase(path)
            catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
            db.seed_inventory_from_catalog(catalog["items"])
            item = db.get_inventory_item("INV-SYN-BATTERY-07")
            self.assertIsNotNone(item)
            self.assertGreaterEqual(int(item["quantity_on_hand"]), 1)


class M14SlaTests(unittest.TestCase):
    def test_endpoint_category_sla_priority(self) -> None:
        sla = SlaEngine()
        ev = sla.evaluate(
            category="endpoint_management",
            queue_id="QUEUE-SYN-DESKTOP",
            created_at_utc="2026-11-26T12:00:00+00:00",
        )
        self.assertEqual(ev.priority, "high")
        self.assertEqual(ev.rule_id, "SLA-ENDPOINT-DESKTOP")


class M14AuthorizationTests(unittest.TestCase):
    def test_employee_cannot_create_case(self) -> None:
        auth = DynamicsAuthorizationEngine()
        decision = auth.authorize(
            role_logical_name="nova_employee",
            table_logical_name="d365_case",
            operation="create",
            actor_employee_id="STAFF-SYN-00007",
            owner_employee_id="STAFF-SYN-00007",
            business_unit_id="BU-SYN-CLINICAL",
            actor_business_unit_id="BU-SYN-CLINICAL",
        )
        self.assertFalse(decision.permitted)

    def test_read_does_not_authorize_reserve(self) -> None:
        auth = DynamicsAuthorizationEngine()
        decision = auth.authorize(
            role_logical_name="d365_case_reader",
            table_logical_name="d365_inventory_item",
            operation="reserve",
            actor_employee_id="STAFF-SYN-00007",
            owner_employee_id="STAFF-SYN-00007",
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        self.assertFalse(decision.permitted)


class M14FinanceGovernanceTests(unittest.TestCase):
    def test_finance_self_approval_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = DynamicsDatabase(path)
            budgets = json.loads((DATA_DIR / "finance_budgets.json").read_text(encoding="utf-8"))
            db.seed_finance_budgets(budgets["budget_lines"])
            fin = FinanceService(db)
            result = fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=50000,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00005",
                po_submitter_employee_id="STAFF-SYN-00005",
            )
            self.assertEqual(result.status, "denied")
            self.assertIn("SEGREGATION_OF_DUTIES_VIOLATION", result.reason_codes)


class M14ScenarioBTests(unittest.TestCase):
    def test_scenario_b_paths_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            m13 = Path(tmp) / "m13.db"
            d365 = Path(tmp) / "d365.db"
            from power_platform.store.database import WorkflowDatabase

            scenario = DynamicsScenarioB(
                dynamics_db=DynamicsDatabase(d365),
                m13_db_path=m13,
            ).run(run_upstream=True, m13_db=WorkflowDatabase(m13))
            self.assertTrue(scenario.get("passed"), scenario)
            self.assertTrue(scenario["path_a_stock_available"]["work_order_id"])
            self.assertTrue(scenario["path_b_procurement"]["po_id"])
            self.assertTrue(scenario["path_b_procurement"]["work_order_id"])
            self.assertEqual(scenario["path_a_stock_available"].get("case_status"), "closed")


if __name__ == "__main__":
    unittest.main()