"""Specialist AgentExecutor — routes skills to existing M7–M16 capabilities."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from a2a.helpers.proto_helpers import (
    get_message_text,
    new_data_part,
    new_task_from_user_message,
    new_text_message,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks.task_updater import TaskUpdater
from a2a.types.a2a_pb2 import Role, TaskState

from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from dynamics365.store.database import DynamicsDatabase
from dynamics365.paths import DYNAMICS_DB
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE
from multi_agent.paths import INTEGRATION_WORKFLOW_DB, REPO_ROOT
from multi_agent.store.ownership_runtime import TASK_OWNERSHIP_STORE
from multi_agent.security.delegation_envelope import DelegationAssertion
from multi_agent.security.runtime_bootstrap import ensure_delegation_signing_key
from multi_agent.security.transport_auth import A2ATransportAuthenticator
from salesforce.store.database import SalesforceDatabase
from salesforce.paths import SF_DB


class SpecialistAgentExecutor(AgentExecutor):
    """Executes approved skills only — never self-approves finance or bypasses auth."""

    def __init__(self, agent_id: str) -> None:
        ensure_delegation_signing_key()
        self._agent_id = agent_id
        self._auth = A2ATransportAuthenticator()
        self._retrieval = PolicyKnowledgeRetrieval()

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        headers = dict(context.call_context.state.get("headers", {}))
        payload = self._parse_task_payload(context)
        skill_id = payload.get("skill_id", "")
        auth = self._auth.authenticate_delegation_request(
            headers=headers,
            assertion_wire=payload.get("delegation_assertion"),
            receiving_agent_id=self._agent_id,
            skill_id=skill_id,
        )
        if not auth.ok:
            updater = TaskUpdater(event_queue, context.task_id, context.context_id)
            task = new_task_from_user_message(context.message)
            task.id = context.task_id
            task.context_id = context.context_id
            await event_queue.enqueue_event(task)
            await updater.reject(
                message=new_text_message(
                    json.dumps({"ok": False, "reason_codes": auth.reason_codes}),
                    role=Role.ROLE_AGENT,
                )
            )
            return

        envelope = payload.get("envelope", {})
        delegation_wire = payload.get("delegation_assertion") or {}
        try:
            delegation = DelegationAssertion.from_wire_dict(delegation_wire)
        except (KeyError, TypeError, ValueError):
            delegation = None
        if delegation and auth.identity and auth.identity.employee_id:
            TASK_OWNERSHIP_STORE.register(
                a2a_task_id=context.task_id,
                agent_id=self._agent_id,
                initiating_employee_id=auth.identity.employee_id,
                orchestration_id=delegation.orchestration_id,
                correlation_id=delegation.correlation_id,
                skill_id=skill_id,
            )

        task = new_task_from_user_message(context.message)
        task.id = context.task_id
        task.context_id = context.context_id
        await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.start_work(message=new_text_message("Processing", role=Role.ROLE_AGENT))
        try:
            if skill_id == "endpoint_slow_read_probe":
                await asyncio.sleep(float(envelope.get("sleep_seconds", 0.5)))
            result = self._invoke_skill(skill_id, envelope, auth.identity.employee_id if auth.identity else "")
        except Exception as exc:  # noqa: BLE001
            await updater.failed(message=new_text_message(str(exc), role=Role.ROLE_AGENT))
            return
        artifact = new_data_part(result)
        await updater.add_artifact([artifact], name=f"{skill_id}-result", last_chunk=True)
        if skill_id == "governed_approved_service_request_execute" and result.get("status") == "success":
            output = result.get("output") or {}
            record_ref = output.get("service_request_id") or output.get("approval_id")
            TASK_OWNERSHIP_STORE.mark_business_committed(context.task_id, str(record_ref or "committed"))
        await updater.complete(
            message=new_text_message(json.dumps(result, sort_keys=True), role=Role.ROLE_AGENT)
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.update_status(
            TaskState.TASK_STATE_CANCELED,
            message=new_text_message("Cancellation acknowledged; committed business effects not reversed.", role=Role.ROLE_AGENT),
        )

    def _parse_task_payload(self, context: RequestContext) -> dict[str, Any]:
        text = get_message_text(context.message)
        if not text:
            return {}
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"skill_id": text.split()[0], "envelope": {}}

    def _invoke_skill(self, skill_id: str, envelope: dict[str, Any], employee_id: str) -> dict[str, Any]:
        device_id = envelope.get("device_id", SCENARIO_B_DEVICE)
        if skill_id == "endpoint_slow_read_probe":
            return {"skill_id": skill_id, "synthetic": True, "delayed": True}
        if skill_id == "governed_approved_service_request_execute":
            from copilot.operations_concierge.contracts import ToolInvocationPlan
            from power_platform.store.database import WorkflowDatabase
            from power_platform.workflows.executor import WorkflowExecutionService

            approval_id = envelope.get("approval_id")
            wf_path = envelope.get("workflow_db_path")
            parameters = envelope.get("parameters") or {}
            if not approval_id or not wf_path:
                return {"ok": False, "reason_codes": ["APPROVAL_CONTEXT_REQUIRED"]}
            wf = WorkflowDatabase(Path(wf_path))
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters=parameters,
                action_version="1.0.0",
                requires_approval=True,
            )
            wf_service = WorkflowExecutionService(wf)
            run = wf_service.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id=employee_id or "STAFF-SYN-00007",
                approver_employee_id=envelope.get("approver_employee_id", "STAFF-SYN-00005"),
                approval_id=approval_id,
                business_unit_id=envelope.get("business_unit_id", "BU-SYN-CLINICAL"),
                session_id=envelope.get("session_id", "A2A-DELEGATION"),
                scenario_key=envelope.get("scenario_key", "m17-a2a-delegation"),
                device_evidence_ref=envelope.get(
                    "device_evidence_ref",
                    "intune/output/scenario_b_endpoint_evidence.json",
                ),
            )
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "status": run.status,
                "reason_codes": run.reason_codes,
                "output": {
                    "service_request_id": run.service_request_id,
                    "correlation_id": run.correlation_id,
                    "integration_event": run.integration_event,
                    "idempotent_replay": run.idempotent_replay,
                    "approval_id": approval_id,
                },
                "idempotent_replay": run.idempotent_replay,
            }
        if skill_id == "endpoint_device_assessment":
            from intune.inventory.catalogue import DeviceInventoryCatalogue

            catalogue = DeviceInventoryCatalogue()
            record = catalogue.get_device(device_id)
            compliance = catalogue.effective_compliance_for_ca(employee_id or "STAFF-SYN-00007", device_id)
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "device_id": device_id,
                "compliance_state": compliance,
                "device_found": record is not None,
            }
        if skill_id == "endpoint_remediation_guidance":
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "device_id": device_id,
                "guidance": "Verify Intune compliance sync, restart device, escalate if encryption absent.",
            }
        if skill_id == "endpoint_mcp_device_compliance":
            from concurrent.futures import ThreadPoolExecutor

            from integration.mcp_stdio_client import mcp_call_tool_sync

            token = "FIXTURE-TOKEN-EMPLOYEE-00007"
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(
                    mcp_call_tool_sync,
                    "nova_device_compliance_v1",
                    {"device_id": device_id},
                    fixture_token=token,
                    workflow_db=INTEGRATION_WORKFLOW_DB,
                )
                mcp_result = future.result(timeout=60)
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "transport": "mcp_stdio",
                "protocol_executed": True,
                "mcp_tool": "nova_device_compliance_v1",
                "result": mcp_result,
            }
        if skill_id == "policy_knowledge_query":
            query = envelope.get("query", "clinical laptop troubleshooting policy")
            persona = envelope.get("persona_key", "clinical_employee")
            hits = self._retrieval.retrieve(query=query, persona_key=persona)
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "abstained": hits.abstain,
                "citation_count": len(hits.permitted_hits),
                "top_document_ids": [c.source_id for c in hits.permitted_hits[:3]],
            }
        if skill_id == "healthcare_case_sla_assessment":
            db = DynamicsDatabase(DYNAMICS_DB)
            case_id = envelope.get("case_id", "CASE-SYN-SCEN-B-ESCALATION")
            row = db.get_case(case_id)
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "case_id": case_id,
                "case_state": row.get("state") if row else "unknown",
                "priority": row.get("priority") if row else None,
            }
        if skill_id == "procurement_stock_assessment":
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "stock_available": False,
                "warehouse": "SYN-WH-01",
                "requisition_required": True,
            }
        if skill_id == "procurement_requisition_prepare":
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "approval_required": True,
                "self_approval_permitted": False,
                "requisition_id": "REQ-PREP-SYN-0001",
            }
        if skill_id == "partner_service_coordination":
            partner = envelope.get("partner_org_id", "ACC-SF-SYN-MEDTECH-01")
            db = SalesforceDatabase(SF_DB)
            partner_row = db.get_account(partner)
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "partner_org_id": partner,
                "partner_status": partner_row.get("account_status") if partner_row else "not_found",
            }
        if skill_id == "security_posture_assessment":
            return {
                "skill_id": skill_id,
                "synthetic": True,
                "risk_level": "medium",
                "topics": ["endpoint_noncompliance", "clinical_laptop_encryption"],
                "escalation_recommended": True,
            }
        raise ValueError(f"Unsupported skill: {skill_id}")