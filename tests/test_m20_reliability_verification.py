"""M20 reliability verification — M16 reconciliation, read retry and M15 cross-checks."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from dataclasses import replace
from pathlib import Path

from agent_evaluation.reliability_harness import run_reliability_probes
from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.operations_concierge.state import RUNTIME_STATE
from integration.authorization.transport import TransportAuthenticator
from integration.reliability.durable_operations import DurableOperationLedger
from integration.reliability.mutation_reconciliation import reconcile_operation
from integration.services.enterprise_operations import EnterpriseOperationsService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE

from tests.m20_test_hygiene import reset_after_m20_tests

REPO = Path(__file__).resolve().parents[1]
EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"


class M20TestMixin:
    def tearDown(self) -> None:
        reset_after_m20_tests()


class M20ReliabilityProbeTests(M20TestMixin, unittest.TestCase):
    def test_reliability_probes_collective(self) -> None:
        result = run_reliability_probes()
        self.assertTrue(result["all_passed"], result)

    def test_m4_and_m2_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)


class M20MutationReconciliationTests(M20TestMixin, unittest.TestCase):
    def test_reconciliation_principal_mismatch_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = DurableOperationLedger(Path(tmp) / "ops.db")
            op_id = f"EX-{uuid.uuid4().hex[:10]}"
            ledger.begin(
                operation_id=op_id,
                mcp_tool_name="nova_service_request_prepare_v1",
                requester_employee_id="STAFF-SYN-00007",
                idempotency_key="idem-1",
                approval_id="APR-1",
            )
            ledger.mark_committed(op_id)
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            other = replace(identity, employee_id="STAFF-SYN-00008")
            result = reconcile_operation(operation_id=op_id, identity=other, ledger=ledger)
            self.assertEqual(result.status, "denied")


class M20IdempotencyAfterReconcileTests(M20TestMixin, unittest.TestCase):
    def test_timeout_reconcile_does_not_duplicate_records(self) -> None:
        probes = run_reliability_probes()
        committed = probes["m16_mutation_timeout_reconcile_committed"]
        self.assertTrue(committed.get("passed"))
        self.assertEqual(committed.get("business_records_created"), 1)


if __name__ == "__main__":
    unittest.main()