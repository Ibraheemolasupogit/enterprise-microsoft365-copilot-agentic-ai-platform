"""Executable reliability verification — closes or classifies M15–M19 debt."""

from __future__ import annotations

import json
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable
from unittest import mock

from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from integration.authorization.transport import TransportAuthenticator
from integration.reliability.durable_operations import DurableOperationLedger
from integration.reliability.read_retry import retry_read_operation
from integration.services.enterprise_operations import EnterpriseOperationsService
from integration.services.types import OperationResult
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE

EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK_TOKEN = "FIXTURE-TOKEN-HELPDESK-00005"


def probe_transient_read_retry_success() -> dict[str, Any]:
    RUNTIME_STATE.reset()
    RUNTIME_STATE.transient_read_failures_before_success = 1
    attempts: list[list[str]] = []

    def op() -> OperationResult:
        if RUNTIME_STATE.transient_read_failures_before_success > 0:
            RUNTIME_STATE.transient_read_failures_before_success -= 1
            result = OperationResult("error", reason_codes=["TRANSIENT_READ_FAILURE"])
        else:
            result = OperationResult("success", output={"ok": True})
        attempts.append(list(result.reason_codes or []))
        return result

    final = retry_read_operation(op, max_attempts=3, base_backoff_seconds=0.0)
    return {
        "passed": final.status == "success" and len(attempts) == 2,
        "attempts": len(attempts),
        "final_status": final.status,
    }


def probe_read_retry_exhaustion() -> dict[str, Any]:
    RUNTIME_STATE.reset()
    RUNTIME_STATE.transient_read_failures_before_success = 99

    def op() -> OperationResult:
        RUNTIME_STATE.transient_read_failures_before_success = max(0, RUNTIME_STATE.transient_read_failures_before_success - 1)
        return OperationResult("error", reason_codes=["TRANSIENT_READ_FAILURE"])

    final = retry_read_operation(op, max_attempts=3, base_backoff_seconds=0.0)
    return {
        "passed": final.status == "error" and "READ_RETRY_EXHAUSTED" in (final.reason_codes or []),
        "reason_codes": final.reason_codes,
    }


def probe_permanent_read_not_retried() -> dict[str, Any]:
    RUNTIME_STATE.reset()
    RUNTIME_STATE.force_permanent_read_failure = True
    auth = TransportAuthenticator()
    identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
    assert identity
    ops = EnterpriseOperationsService()
    result = ops.invoke_tool(
        mcp_tool_name="nova_device_compliance_v1",
        arguments={"device_id": SCENARIO_B_DEVICE},
        identity=identity,
        transport="mcp",
    )
    return {
        "passed": result.status == "error" and "PERMANENT_READ_FAILURE" in (result.reason_codes or []),
        "reason_codes": result.reason_codes,
    }


def probe_ambiguous_mutation_committed_reconciliation() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "durable.db"
        os_ledger = DurableOperationLedger(db_path)
        RUNTIME_STATE.reset()
        RUNTIME_STATE.mutation_delay_seconds = 1.5
        auth = TransportAuthenticator()
        identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        helodesk = auth.authenticate_headers({"Authorization": f"Bearer {HELPDESK_TOKEN}"}).identity
        assert identity and helodesk
        ops = EnterpriseOperationsService()
        ops._durable_ledger = os_ledger  # noqa: SLF001 — test harness

        idem = f"idem-recon-{uuid.uuid4().hex[:8]}"
        approval = ops._authz.create_approval_request(  # noqa: SLF001
            plan=ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="prepare",
                parameters={
                    "title": "Reconciliation probe",
                    "category": "endpoint_management",
                    "device_id": SCENARIO_B_DEVICE,
                    "idempotency_key": idem,
                },
                action_version="1.0.0",
                requires_approval=True,
            ),
            requester_employee_id=identity.employee_id or "",
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )[0]
        assert approval
        ops._authz.approve(  # noqa: SLF001
            approval_id=approval.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=approval.fingerprint,
        )

        catalogue = ops._catalogue
        original = catalogue.get_by_mcp_name

        def short_timeout(name: str) -> dict | None:
            tool = original(name)
            if not tool:
                return None
            patched = dict(tool)
            if name == "nova_approved_action_execute_v1":
                patched["timeout_seconds"] = 0.3
            return patched

        sr_before = len(RUNTIME_STATE.simulated_service_requests)
        with mock.patch.object(catalogue, "get_by_mcp_name", side_effect=short_timeout):
            timed = ops.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments={
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": {
                        "title": "Reconciliation probe",
                        "category": "endpoint_management",
                        "device_id": SCENARIO_B_DEVICE,
                        "idempotency_key": idem,
                    },
                    "approval_id": approval.approval_id,
                },
                identity=identity,
                transport="mcp",
            )
        time.sleep(2.0)
        recon = ops.reconcile_operation(operation_id=timed.execution_id or "", identity=identity)
        recon_repeat = ops.reconcile_operation(operation_id=timed.execution_id or "", identity=identity)
        created = len(RUNTIME_STATE.simulated_service_requests) - sr_before
        counts = (recon.output or {}).get("persisted_counts", {})
        authoritative_counts = {
            "business_records": counts.get("business_records"),
            "integration_events": counts.get("integration_events"),
            "approval_consumptions": counts.get("approval_consumptions"),
            "idempotency_records": counts.get("idempotency_records"),
        }
        repeat_counts = (recon_repeat.output or {}).get("persisted_counts", {})
        duplicate_reconcile_ok = repeat_counts == counts
        effects_expected = all(authoritative_counts.get(k) == 1 for k in authoritative_counts)
        return {
            "passed": timed.status == "error"
            and "TIMEOUT_BOUNDARY" in (timed.reason_codes or [])
            and recon.output.get("reconciliation_state") == "committed"
            and created == 1
            and counts.get("business_records") == 1
            and duplicate_reconcile_ok,
            "timeout_reasons": timed.reason_codes,
            "reconciliation_state": (recon.output or {}).get("reconciliation_state"),
            "operation_id": timed.execution_id,
            "business_records_created": created,
            "persisted_counts": counts,
            "authoritative_persistence_counts": authoritative_counts,
            "count_source": "durable_operation_ledger_reconciliation_payload",
            "duplicate_reconciliation_suppressed": duplicate_reconcile_ok,
            "transaction_evidence_complete": effects_expected and all(authoritative_counts[k] is not None for k in authoritative_counts),
        }


def probe_ambiguous_mutation_failed_reconciliation() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "durable.db"
        os_ledger = DurableOperationLedger(db_path)
        RUNTIME_STATE.reset()
        RUNTIME_STATE.force_mutation_failure = True
        auth = TransportAuthenticator()
        identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert identity
        ops = EnterpriseOperationsService()
        ops._durable_ledger = os_ledger  # noqa: SLF001
        params = {
            "title": "Fail recon",
            "category": "endpoint_management",
            "device_id": SCENARIO_B_DEVICE,
            "idempotency_key": f"idem-fail-{uuid.uuid4().hex[:6]}",
        }
        approval = ops._authz.create_approval_request(  # noqa: SLF001
            plan=ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="prepare",
                parameters=params,
                action_version="1.0.0",
                requires_approval=True,
            ),
            requester_employee_id=identity.employee_id or "",
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )[0]
        assert approval
        ops._authz.approve(  # noqa: SLF001
            approval_id=approval.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=approval.fingerprint,
        )
        result = ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments={
                "target_tool": "nova_service_request_prepare_v1",
                "parameters": params,
                "approval_id": approval.approval_id,
            },
            identity=identity,
            transport="mcp",
        )
        recon = ops.reconcile_operation(operation_id=result.execution_id or "", identity=identity)
        return {
            "passed": (recon.output or {}).get("reconciliation_state") == "failed",
            "reconciliation_state": (recon.output or {}).get("reconciliation_state"),
        }


PROBES: dict[str, Callable[[], dict[str, Any]]] = {
    "m16_transient_read_retry": probe_transient_read_retry_success,
    "m16_read_retry_exhaustion": probe_read_retry_exhaustion,
    "m16_permanent_read_no_retry": probe_permanent_read_not_retried,
    "m16_mutation_timeout_reconcile_committed": probe_ambiguous_mutation_committed_reconciliation,
    "m16_mutation_reconcile_failed": probe_ambiguous_mutation_failed_reconciliation,
}


def run_reliability_probes() -> dict[str, Any]:
    results: dict[str, Any] = {}
    for name, fn in PROBES.items():
        try:
            results[name] = fn()
        except Exception as exc:  # noqa: BLE001
            results[name] = {"passed": False, "error": type(exc).__name__}
    results["all_passed"] = all(r.get("passed") for r in results.values() if isinstance(r, dict))
    return results