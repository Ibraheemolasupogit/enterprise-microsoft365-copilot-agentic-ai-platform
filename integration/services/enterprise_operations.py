"""Shared enterprise operations facade — transport adapters delegate here."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Literal

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from copilot.operations_concierge.tools.executor import ConciergeToolExecutor
from power_platform.store.database import WorkflowDatabase
from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.paths import DYNAMICS_DB
from dynamics365.store.database import DynamicsDatabase
from integration.authorization.transport import TransportIdentity
from integration.observability.audit import GLOBAL_AUDIT_LOG, ToolAuditRecord
from integration.observability.metrics import GLOBAL_METRICS
from integration.reliability.durable_operations import DurableOperationLedger
from integration.reliability.execution import run_with_timeout
from integration.reliability.mutation_reconciliation import reconcile_operation as reconcile_durable_operation
from integration.reliability.persisted_effects import approval_consumed, delta_effects, snapshot_effects
from integration.reliability.read_retry import retry_read_operation
from power_platform.workflows.executor import WorkflowExecutionService
from integration.security.identity_binding import reject_identity_spoofing_in_arguments
from integration.security.limits import (
    sanitise_error_detail,
    validate_argument_payload,
    validate_tool_input_schema,
)
from integration.services.catalogue import EnterpriseToolCatalogue
from integration.services.types import OperationResult
from integration.services.runtime_stores import open_dynamics_database, open_salesforce_database
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.paths import DATA_DIR as SF_DATA
from salesforce.store.database import SalesforceDatabase

TransportKind = Literal["mcp", "rest"]


class EnterpriseOperationsService:
    """Mediates M4–M15 business services without duplicating business rules in adapters."""

    def __init__(
        self,
        *,
        dynamics_db: DynamicsDatabase | None = None,
        salesforce_db: SalesforceDatabase | None = None,
        dynamics_path: Path | None = None,
        salesforce_path: Path | None = None,
        workflow_db: WorkflowDatabase | None = None,
        authorization_engine: TransactionAuthorizationEngine | None = None,
        tool_executor: ConciergeToolExecutor | None = None,
    ) -> None:
        self._catalogue = EnterpriseToolCatalogue()
        authz = authorization_engine or TransactionAuthorizationEngine()
        self._authz = authz
        self._executor = tool_executor or ConciergeToolExecutor(authz)
        self._workflow_db = workflow_db
        self._d365_authz = DynamicsAuthorizationEngine()
        self._sf_authz = SalesforceAuthorizationEngine()
        self._dynamics = dynamics_db or open_dynamics_database(dynamics_path or DYNAMICS_DB)
        self._salesforce = salesforce_db or open_salesforce_database(salesforce_path)
        self._durable_ledger = DurableOperationLedger()

    def reconcile_operation(self, *, operation_id: str, identity: TransportIdentity) -> OperationResult:
        """Authorised reconciliation for uncertain mutation transport outcomes."""
        return reconcile_durable_operation(
            operation_id=operation_id,
            identity=identity,
            ledger=self._durable_ledger,
            authorization_engine=self._authz,
        )

    def invoke_tool(
        self,
        *,
        mcp_tool_name: str,
        arguments: dict[str, Any] | None,
        identity: TransportIdentity,
        transport: TransportKind,
        correlation_id: str | None = None,
        user_message: str = "",
        persona_key: str = "clinical_employee",
    ) -> OperationResult:
        started = time.perf_counter()
        execution_id = GLOBAL_AUDIT_LOG.new_execution_id()
        tool_def = self._catalogue.get_by_mcp_name(mcp_tool_name)
        if not tool_def:
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=["UNKNOWN_MCP_TOOL"], execution_id=execution_id),
            )

        ok, limit_errors = validate_argument_payload(arguments or {})
        if not ok:
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=limit_errors, execution_id=execution_id),
            )

        schema_props = frozenset((tool_def.get("input_schema") or {}).get("properties", {}).keys())
        ok, spoof_errors = reject_identity_spoofing_in_arguments(arguments, permitted_keys=schema_props)
        if not ok:
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=spoof_errors, execution_id=execution_id),
            )

        ok, schema_errors = validate_tool_input_schema(arguments, tool_def.get("input_schema"))
        if not ok:
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=schema_errors, execution_id=execution_id),
            )

        timeout_s = float(tool_def.get("timeout_seconds", 45))
        core_result, timed_out = run_with_timeout(
            lambda: self._invoke_tool_core(
                mcp_tool_name=mcp_tool_name,
                arguments=arguments,
                identity=identity,
                transport=transport,
                correlation_id=correlation_id,
                user_message=user_message,
                persona_key=persona_key,
                tool_def=tool_def,
                execution_id=execution_id,
                started=started,
            ),
            timeout_seconds=timeout_s,
        )
        if timed_out:
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult(
                    "error",
                    reason_codes=["TIMEOUT_BOUNDARY", "UNDERLYING_MUTATION_STATE_UNKNOWN"],
                    execution_id=execution_id,
                ),
            )
        return core_result

    def _invoke_tool_core(
        self,
        *,
        mcp_tool_name: str,
        arguments: dict[str, Any] | None,
        identity: TransportIdentity,
        transport: TransportKind,
        correlation_id: str | None,
        user_message: str,
        persona_key: str,
        tool_def: dict[str, Any],
        execution_id: str,
        started: float,
    ) -> OperationResult:
        internal = tool_def["internal_tool_id"]
        employee_id = identity.employee_id
        role_id = identity.concierge_role_id or "ROLE-EMPLOYEE"
        if not employee_id and not tool_def.get("mutation"):
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=["EMPLOYEE_CONTEXT_REQUIRED"], execution_id=execution_id),
            )
        if not employee_id and tool_def.get("mutation"):
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("denied", reason_codes=["MUTATION_REQUIRES_USER_CONTEXT"], execution_id=execution_id),
            )

        args = arguments or {}

        try:
            if internal in {
                "onboarding_status_enquiry",
                "device_compliance_enquiry",
                "policy_knowledge_assistance",
                "purchase_order_status",
            }:
                plan = ToolInvocationPlan(
                    tool_id=internal,
                    transaction_kind="read",
                    parameters=args,
                    action_version=tool_def["version"],
                    requires_approval=False,
                )
                def read_once() -> OperationResult:
                    result = self._executor.execute_read(
                        plan=plan,
                        role_id=role_id,
                        requester_employee_id=employee_id or "STAFF-SYN-00007",
                        persona_key=args.get("persona_key", persona_key),
                        user_message=user_message,
                    )
                    return OperationResult(
                        result.status,
                        output=result.output,
                        reason_codes=result.reason_codes,
                        execution_id=execution_id,
                    )

                read_result = retry_read_operation(read_once)
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    read_result,
                )

            if internal == "dynamics_service_case_lookup":
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    self._dynamics_case_lookup(args, identity, execution_id),
                )

            if internal == "dynamics_work_order_lookup":
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    self._dynamics_work_order_lookup(args, identity, execution_id),
                )

            if internal == "dynamics_inventory_availability":
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    self._dynamics_inventory_lookup(args, identity, execution_id),
                )

            if internal == "salesforce_partner_service_status":
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    self._salesforce_partner_status(args, identity, execution_id),
                )

            if internal in {"service_request_prepare", "procurement_request_prepare"}:
                plan = ToolInvocationPlan(
                    tool_id=internal,
                    transaction_kind="prepare",
                    parameters=args,
                    action_version=tool_def["version"],
                    requires_approval=True,
                )
                result = self._executor.execute_prepare(
                    plan=plan,
                    role_id=role_id,
                    requester_employee_id=employee_id or "",
                    user_message=user_message,
                )
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    OperationResult(result.status, output=result.output, reason_codes=result.reason_codes, execution_id=execution_id),
                )

            if internal == "human_approval_request":
                target_mcp = str(args.get("target_tool", ""))
                target_internal = self._catalogue.internal_id_for_mcp(target_mcp)
                if not target_internal:
                    return self._finish(
                        mcp_tool_name,
                        transport,
                        correlation_id,
                        identity,
                        started,
                        OperationResult("denied", reason_codes=["UNKNOWN_TARGET_TOOL"], execution_id=execution_id),
                    )
                plan = ToolInvocationPlan(
                    tool_id=target_internal,
                    transaction_kind="request_approval",
                    parameters=dict(args.get("parameters") or {}),
                    action_version=tool_def["version"],
                    requires_approval=True,
                )
                record, errors = self._authz.create_approval_request(
                    plan=plan,
                    requester_employee_id=employee_id or "",
                    approver_employee_id=str(args["approver_employee_id"]),
                    resource_id=args.get("resource_id"),
                )
                if not record:
                    return self._finish(
                        mcp_tool_name,
                        transport,
                        correlation_id,
                        identity,
                        started,
                        OperationResult("denied", reason_codes=errors, execution_id=execution_id),
                    )
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    OperationResult(
                        "success",
                        output={
                            "approval_id": record.approval_id,
                            "status": record.status,
                            "expires_at": record.expires_at_iso,
                            "action_fingerprint": record.fingerprint,
                        },
                        execution_id=execution_id,
                    ),
                )

            if internal == "approved_action_execute":
                target_mcp = str(args.get("target_tool", ""))
                target_internal = self._catalogue.internal_id_for_mcp(target_mcp)
                if not target_internal:
                    return self._finish(
                        mcp_tool_name,
                        transport,
                        correlation_id,
                        identity,
                        started,
                        OperationResult("denied", reason_codes=["UNKNOWN_TARGET_TOOL"], execution_id=execution_id),
                    )
                plan = ToolInvocationPlan(
                    tool_id=target_internal,
                    transaction_kind="execute",
                    parameters=dict(args.get("parameters") or {}),
                    action_version=tool_def["version"],
                    requires_approval=True,
                )
                approval_id = str(args.get("approval_id", ""))
                phase = self._authz.authorize_phase(
                    phase="execute",
                    role_id=role_id,
                    tool_id=target_internal,
                    requester_employee_id=employee_id or "",
                    user_message=user_message,
                )
                if not phase.permitted:
                    return self._finish(
                        mcp_tool_name,
                        transport,
                        correlation_id,
                        identity,
                        started,
                        OperationResult("denied", reason_codes=phase.reason_codes, execution_id=execution_id),
                    )
                idem_key = plan.parameters.get("idempotency_key")
                self._durable_ledger.begin(
                    operation_id=execution_id,
                    mcp_tool_name=target_mcp,
                    requester_employee_id=employee_id or "",
                    idempotency_key=str(idem_key) if idem_key else None,
                    approval_id=approval_id,
                )
                fault_active = (
                    RUNTIME_STATE.force_mutation_failure
                    or RUNTIME_STATE.mutation_delay_seconds > 0
                    or os.environ.get("NOVA_FAULT_MUTATION_FAILURE") == "1"
                    or bool(os.environ.get("NOVA_FAULT_MUTATION_DELAY_SECONDS", "").strip())
                )
                use_m13 = (
                    self._workflow_db is not None
                    and target_internal == "service_request_prepare"
                    and not fault_active
                )
                wf_before = snapshot_effects(self._workflow_db) if use_m13 else None
                if use_m13:
                    approval_row = self._authz._approval_backend.get_approval(approval_id)  # noqa: SLF001
                    approver = approval_row.approver_employee_id if approval_row else "STAFF-SYN-00005"
                    wf = WorkflowExecutionService(self._workflow_db)
                    wf_result = wf.submit_service_request(
                        plan=plan,
                        role_id=role_id,
                        requester_employee_id=employee_id or "",
                        approver_employee_id=approver,
                        approval_id=approval_id,
                        business_unit_id="BU-SYN-CLINICAL",
                        session_id=execution_id[:20],
                        scenario_key="mcp_approved_execute",
                        device_evidence_ref=None,
                    )
                    from copilot.operations_concierge.contracts import ToolExecutionResult

                    result = ToolExecutionResult(
                        plan.tool_id,
                        wf_result.status,
                        output=wf_result.to_dict(),
                        reason_codes=wf_result.reason_codes,
                    )
                else:
                    simulated_sr_before = len(RUNTIME_STATE.simulated_service_requests)
                    result = self._executor.execute_mutation(
                        plan=plan,
                        role_id=role_id,
                        requester_employee_id=employee_id or "",
                        approval_id=approval_id,
                        user_message=user_message,
                    )
                if result.status == "success":
                    if use_m13 and wf_before is not None:
                        assert self._workflow_db is not None
                        effects = delta_effects(wf_before, snapshot_effects(self._workflow_db))
                        consumed = approval_consumed(self._workflow_db, approval_id)
                        self._durable_ledger.mark_committed(
                            execution_id,
                            business_record_count=effects.business_records,
                            integration_event_count=effects.integration_events,
                            approval_consumed=consumed,
                        )
                    else:
                        created = len(RUNTIME_STATE.simulated_service_requests) - simulated_sr_before
                        consumed = 1 if approval_id else 0
                        self._durable_ledger.mark_committed(
                            execution_id,
                            business_record_count=max(0, created),
                            integration_event_count=0,
                            approval_consumed=consumed,
                        )
                elif result.status == "error":
                    self._durable_ledger.mark_failed(
                        execution_id,
                        reason_codes=list(result.reason_codes or ["MUTATION_FAILED"]),
                    )
                output = dict(result.output or {})
                output["durable_operation_id"] = execution_id
                return self._finish(
                    mcp_tool_name,
                    transport,
                    correlation_id,
                    identity,
                    started,
                    OperationResult(result.status, output=output, reason_codes=result.reason_codes, execution_id=execution_id),
                )

        except Exception as exc:  # noqa: BLE001 — surface sanitised adapter error
            return self._finish(
                mcp_tool_name,
                transport,
                correlation_id,
                identity,
                started,
                OperationResult("error", reason_codes=[sanitise_error_detail(str(exc))], execution_id=execution_id),
            )

        return self._finish(
            mcp_tool_name,
            transport,
            correlation_id,
            identity,
            started,
            OperationResult("error", reason_codes=["HANDLER_NOT_CONFIGURED"], execution_id=execution_id),
        )

    def _dynamics_case_lookup(
        self,
        args: dict[str, Any],
        identity: TransportIdentity,
        execution_id: str,
    ) -> OperationResult:
        case_id = str(args.get("case_id", ""))
        case = self._dynamics.get_case(case_id)
        if not case:
            return OperationResult("success", output={"found": False}, execution_id=execution_id)
        d365_role = identity.dynamics_role_logical_name or "nova_employee"
        decision = self._d365_authz.authorize(
            role_logical_name=d365_role,
            table_logical_name="d365_case",
            operation="read",
            actor_employee_id=identity.employee_id or "",
            owner_employee_id=case.get("requester_employee_id"),
            business_unit_id=case.get("business_unit_id"),
            actor_business_unit_id=case.get("business_unit_id"),
        )
        if not decision.permitted:
            return OperationResult("denied", reason_codes=decision.reason_codes, execution_id=execution_id)
        safe = {k: case[k] for k in case if k not in {"internal_notes", "sensitive_payload"}}
        return OperationResult(
            "success",
            output={"found": True, "case": safe, "system_of_record": "dynamics365"},
            execution_id=execution_id,
        )

    def _dynamics_work_order_lookup(
        self,
        args: dict[str, Any],
        identity: TransportIdentity,
        execution_id: str,
    ) -> OperationResult:
        work_order_id = str(args.get("work_order_id", ""))
        workorder = self._dynamics.get_workorder(work_order_id)
        if not workorder:
            return OperationResult("success", output={"found": False}, execution_id=execution_id)
        d365_role = identity.dynamics_role_logical_name or "d365_field_engineer"
        decision = self._d365_authz.authorize(
            role_logical_name=d365_role,
            table_logical_name="d365_workorder",
            operation="read",
            actor_employee_id=identity.employee_id or "",
            owner_employee_id=workorder.get("owner_employee_id"),
            business_unit_id=workorder.get("business_unit_id"),
            actor_business_unit_id=workorder.get("business_unit_id"),
        )
        if not decision.permitted:
            return OperationResult("denied", reason_codes=decision.reason_codes, execution_id=execution_id)
        return OperationResult("success", output={"found": True, "work_order": workorder}, execution_id=execution_id)

    def _dynamics_inventory_lookup(
        self,
        args: dict[str, Any],
        identity: TransportIdentity,
        execution_id: str,
    ) -> OperationResult:
        item_id = str(args.get("item_id", ""))
        item = self._dynamics.get_inventory_item(item_id)
        if not item:
            return OperationResult("success", output={"found": False, "item_id": item_id}, execution_id=execution_id)
        d365_role = identity.dynamics_role_logical_name or "d365_field_engineer"
        decision = self._d365_authz.authorize(
            role_logical_name=d365_role,
            table_logical_name="d365_inventory_item",
            operation="read",
            actor_employee_id=identity.employee_id or "",
            owner_employee_id=None,
            business_unit_id="BU-SYN-IT",
            actor_business_unit_id="BU-SYN-IT",
        )
        if not decision.permitted:
            return OperationResult("denied", reason_codes=decision.reason_codes, execution_id=execution_id)
        return OperationResult(
            "success",
            output={
                "found": True,
                "item_id": item_id,
                "available_quantity": item.get("quantity_available"),
                "warehouse_id": item.get("warehouse_id"),
            },
            execution_id=execution_id,
        )

    def _salesforce_partner_status(
        self,
        args: dict[str, Any],
        identity: TransportIdentity,
        execution_id: str,
    ) -> OperationResult:
        partner_account_id = str(args.get("partner_account_id", ""))
        external_case_id = str(args.get("external_case_id", ""))
        sf_role = identity.salesforce_role_logical_name or "partner_field_engineer"
        role_cfg = self._sf_authz._roles.get(sf_role)
        if not role_cfg:
            return OperationResult("denied", reason_codes=["UNKNOWN_PARTNER_ROLE"], execution_id=execution_id)
        scope = role_cfg.get("partner_account_scope")
        if scope and partner_account_id not in scope:
            return OperationResult("denied", reason_codes=["PARTNER_ACCOUNT_DENIED"], execution_id=execution_id)

        case = self._salesforce.get_case_by_external_id(external_case_id)
        if not case:
            return OperationResult("success", output={"found": False, "system_of_record": "dynamics365"}, execution_id=execution_id)
        if case.get("sf_account_id") != partner_account_id:
            return OperationResult("denied", reason_codes=["CROSS_PARTNER_CASE_DENIED"], execution_id=execution_id)

        mappings = json.loads((SF_DATA / "field_mappings.json").read_text(encoding="utf-8"))
        outbound_allow = set(mappings.get("outbound_field_allowlist", []))
        denied = set(mappings.get("denied_inbound_fields", []))

        payload = {
            "external_case_id": external_case_id,
            "partner_account_id": partner_account_id,
            "status": case.get("status"),
            "service_summary": case.get("service_summary"),
            "correlation_id": case.get("correlation_id"),
            "system_of_record_case": "dynamics365",
        }
        for field in list(payload.keys()):
            if field in denied or field not in outbound_allow and field not in {
                "external_case_id",
                "partner_account_id",
                "status",
                "service_summary",
                "correlation_id",
                "system_of_record_case",
            }:
                payload.pop(field, None)

        if "employee_email" in case:
            return OperationResult("denied", reason_codes=["SENSITIVE_FIELD_EXCLUDED"], execution_id=execution_id)

        return OperationResult("success", output={"found": True, "partner_service": payload}, execution_id=execution_id)

    def _finish(
        self,
        tool_name: str,
        transport: TransportKind,
        correlation_id: str | None,
        identity: TransportIdentity,
        started: float,
        result: OperationResult,
    ) -> OperationResult:
        latency_ms = (time.perf_counter() - started) * 1000
        GLOBAL_METRICS.record(tool_name, result.status, latency_ms)
        GLOBAL_AUDIT_LOG.append(
            ToolAuditRecord(
                execution_id=result.execution_id or GLOBAL_AUDIT_LOG.new_execution_id(),
                correlation_id=correlation_id,
                transport=transport,
                tool_name=tool_name,
                outcome=result.status,
                reason_codes=result.reason_codes or [],
                latency_ms=latency_ms,
                identity=identity.to_audit_dict(),
            )
        )
        return result