"""Reconcile uncertain mutation outcomes using durable operation identifiers."""

from __future__ import annotations

from copilot.operations_concierge.contracts import ToolInvocationPlan
from integration.authorization.transport import TransportIdentity
from integration.reliability.durable_operations import DurableOperationLedger, DurableOperationRecord
from integration.services.catalogue import EnterpriseToolCatalogue
from integration.services.types import OperationResult


def reconcile_operation(
    *,
    operation_id: str,
    identity: TransportIdentity,
    ledger: DurableOperationLedger | None = None,
    authorization_engine: object | None = None,
) -> OperationResult:
    """
    Revalidate authorization and return committed, failed or unknown reconciliation state.
  Does not automatically retry non-idempotent mutations.
    """
    store = ledger or DurableOperationLedger()
    record = store.get(operation_id)
    if not record:
        return OperationResult(
            "error",
            reason_codes=["OPERATION_NOT_FOUND"],
            execution_id=operation_id,
            output={"reconciliation_state": "unknown"},
        )

    employee_id = identity.employee_id or ""
    if employee_id != record.requester_employee_id:
        return OperationResult(
            "denied",
            reason_codes=["RECONCILIATION_PRINCIPAL_MISMATCH"],
            execution_id=operation_id,
            output={"reconciliation_state": "denied"},
        )

    if record.state == "in_progress":
        return OperationResult(
            "error",
            reason_codes=["UNDERLYING_MUTATION_STATE_UNKNOWN", "RECONCILIATION_IN_PROGRESS"],
            execution_id=operation_id,
            output={
                "reconciliation_state": "unknown",
                "operation_id": operation_id,
            },
        )

    if record.state == "failed":
        return OperationResult(
            "success",
            reason_codes=record.reason_codes or ["MUTATION_FAILED"],
            execution_id=operation_id,
            output=_reconciliation_payload(record, reconciliation_state="failed"),
        )

    if record.state == "committed":
        auth_ok, auth_reasons = _revalidate_execution_authorization(
            record=record,
            identity=identity,
            authorization_engine=authorization_engine,
        )
        if not auth_ok:
            return OperationResult(
                "denied",
                reason_codes=auth_reasons,
                execution_id=operation_id,
                output={"reconciliation_state": "denied"},
            )
        return OperationResult(
            "success",
            reason_codes=["RECONCILIATION_COMMITTED"],
            execution_id=operation_id,
            output=_reconciliation_payload(record, reconciliation_state="committed"),
        )

    return OperationResult(
        "error",
        reason_codes=["RECONCILIATION_STATE_UNSUPPORTED"],
        execution_id=operation_id,
        output={"reconciliation_state": "unknown"},
    )


def _reconciliation_payload(record: DurableOperationRecord, *, reconciliation_state: str) -> dict:
    return {
        "reconciliation_state": reconciliation_state,
        "operation_id": record.operation_id,
        "mcp_tool_name": record.mcp_tool_name,
        "idempotency_key": record.idempotency_key,
        "approval_consumed": record.approval_consumed,
        "persisted_counts": {
            "business_records": record.business_record_count,
            "integration_events": record.integration_event_count,
            "approval_consumptions": record.approval_consumed,
            "idempotency_records": 1 if record.idempotency_key else 0,
        },
        "underlying_mutation_rolled_back": False,
    }


def _revalidate_execution_authorization(
    *,
    record: DurableOperationRecord,
    identity: TransportIdentity,
    authorization_engine: object | None,
) -> tuple[bool, list[str]]:
    if authorization_engine is None:
        from copilot.operations_concierge.authorization import TransactionAuthorizationEngine

        authorization_engine = TransactionAuthorizationEngine()

    catalogue = EnterpriseToolCatalogue()
    internal = catalogue.internal_id_for_mcp(record.mcp_tool_name)
    if not internal:
        return False, ["UNKNOWN_TARGET_TOOL"]
    role_id = identity.concierge_role_id or "ROLE-EMPLOYEE"
    parameters: dict = {}
    if record.approval_id:
        approval = authorization_engine._approval_backend.get_approval(record.approval_id)  # noqa: SLF001
        if approval:
            parameters = dict(approval.parameters)
        elif record.idempotency_key:
            parameters = {"idempotency_key": record.idempotency_key}
    elif record.idempotency_key:
        parameters = {"idempotency_key": record.idempotency_key}
    plan = ToolInvocationPlan(
        tool_id=internal,
        transaction_kind="execute",
        parameters=parameters,
        action_version="1.0.0",
        requires_approval=True,
    )
    phase = authorization_engine.authorize_phase(  # type: ignore[union-attr]
        phase="execute",
        role_id=role_id,
        tool_id=internal,
        requester_employee_id=identity.employee_id or "",
        user_message="",
    )
    if not phase.permitted:
        return False, list(phase.reason_codes)
    if record.approval_id:
        approval = authorization_engine._approval_backend.get_approval(record.approval_id)  # noqa: SLF001
        if approval and approval.status == "consumed" and record.state == "committed":
            return True, ["RECONCILIATION_AUTHORIZED_CONSUMED_APPROVAL"]
        valid, reasons = authorization_engine.validate_execution(  # type: ignore[union-attr]
            approval_id=record.approval_id,
            executor_employee_id=identity.employee_id or "",
            plan=plan,
        )
        if not valid:
            return False, reasons
    return True, ["RECONCILIATION_AUTHORIZED"]