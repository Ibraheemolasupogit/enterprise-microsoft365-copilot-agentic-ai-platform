"""Deterministic multi-agent orchestration engine for Operations Concierge."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from multi_agent.a2a.client_bridge import A2ADelegationClient
from multi_agent.observability.audit import GLOBAL_ORCHESTRATION_AUDIT
from multi_agent.observability.metrics import GLOBAL_METRICS
from multi_agent.orchestration.context_envelope import ContextEnvelope
from multi_agent.paths import DATA_DIR
from multi_agent.security.delegation_guard import DelegationGuard
from multi_agent.store.database import OrchestrationDatabase

EMPLOYEE_TOKEN_SCENARIO = "FIXTURE-TOKEN-EMPLOYEE-00007"
A2A_OPS_TOKEN = "FIXTURE-TOKEN-A2A-OPS"


class MultiAgentOrchestrator:
    COORDINATOR_ID = "AGENT-SYN-OPS"

    def __init__(self, db_path: Path) -> None:
        self._db = OrchestrationDatabase(db_path)
        self._client = A2ADelegationClient()
        self._guard = DelegationGuard()

    def reset(self) -> None:
        self._db.reset()

    def classify_request(self, message: str) -> str:
        lowered = message.lower()
        if "laptop" in lowered or "endpoint" in lowered:
            return "clinical_laptop_failure"
        if "policy" in lowered:
            return "policy_knowledge"
        return "enterprise_operations"

    def build_plan(self, request_class: str) -> dict[str, Any]:
        if request_class != "clinical_laptop_failure":
            return {"request_class": request_class, "steps": []}
        return {
            "request_class": request_class,
            "steps": [
                {"phase": "parallel_assessment", "mode": "parallel", "delegations": [
                    {"agent_id": "AGENT-SYN-ENDPOINT", "skill_id": "endpoint_device_assessment"},
                    {"agent_id": "AGENT-SYN-KNOWLEDGE", "skill_id": "policy_knowledge_query"},
                    {"agent_id": "AGENT-SYN-D365-OPS", "skill_id": "healthcare_case_sla_assessment"},
                    {"agent_id": "AGENT-SYN-PROCUREMENT", "skill_id": "procurement_stock_assessment"},
                    {"agent_id": "AGENT-SYN-PARTNER", "skill_id": "partner_service_coordination"},
                ]},
                {"phase": "mcp_compliance", "mode": "sequential", "delegations": [
                    {"agent_id": "AGENT-SYN-ENDPOINT", "skill_id": "endpoint_mcp_device_compliance"},
                ]},
                {"phase": "risk_review", "mode": "sequential", "delegations": [
                    {"agent_id": "AGENT-SYN-SECURITY", "skill_id": "security_posture_assessment"},
                ]},
                {"phase": "requisition_prepare", "mode": "sequential", "delegations": [
                    {"agent_id": "AGENT-SYN-PROCUREMENT", "skill_id": "procurement_requisition_prepare"},
                ]},
            ],
        }

    def run_orchestration(
        self,
        *,
        message: str,
        initiating_employee_id: str = "STAFF-SYN-00007",
        device_id: str = "DEV-SYN-00007",
        correlation_id: str | None = None,
        include_denial_probe: bool = False,
        duplicate_idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        correlation_id = correlation_id or f"CORR-M17-{uuid.uuid4().hex[:8].upper()}"
        orchestration_id = f"ORCH-{uuid.uuid4().hex[:12].upper()}"
        request_class = self.classify_request(message)
        plan = self.build_plan(request_class)

        self._db.create_orchestration(
            orchestration_id=orchestration_id,
            correlation_id=correlation_id,
            initiating_employee_id=initiating_employee_id,
            coordinating_agent_id=self.COORDINATOR_ID,
            plan=plan,
        )
        GLOBAL_ORCHESTRATION_AUDIT.record(
            "orchestration_plan",
            {"orchestration_id": orchestration_id, "plan": plan, "correlation_id": correlation_id},
        )

        envelope = ContextEnvelope(
            initiating_employee_id=initiating_employee_id,
            correlation_id=correlation_id,
            fields={
                "scenario_key": "SCEN-F-multi-agent-ops",
                "device_id": device_id,
                "employee_id": initiating_employee_id,
                "query": "clinical laptop encryption troubleshooting",
                "case_id": "CASE-SYN-SCEN-B-ESCALATION",
                "partner_org_id": "ACC-SF-SYN-MEDTECH-01",
                "persona_key": "clinical_employee",
            },
        )
        ok_env, env_reasons = envelope.validate()
        if not ok_env:
            return {"ok": False, "reason_codes": env_reasons, "orchestration_id": orchestration_id}

        delegation_chain: list[str] = [self.COORDINATOR_ID]
        step_results: list[dict[str, Any]] = []
        depth = 1
        GLOBAL_METRICS.max_depth_observed = max(GLOBAL_METRICS.max_depth_observed, depth)

        for step in plan.get("steps", []):
            delegations = step.get("delegations", [])
            phase_outputs: list[dict[str, Any]] = []
            for delegation in delegations:
                agent_id = delegation["agent_id"]
                skill_id = delegation["skill_id"]
                task_id = OrchestrationDatabase.new_task_id()
                idem = duplicate_idempotency_key if skill_id == "endpoint_device_assessment" else None
                created = self._db.record_task(
                    task_id=task_id,
                    orchestration_id=orchestration_id,
                    delegated_agent_id=agent_id,
                    skill_id=skill_id,
                    correlation_id=correlation_id,
                    initiating_employee_id=initiating_employee_id,
                    status="delegating",
                    input_envelope=envelope.to_dict(),
                    delegation_depth=depth,
                    idempotency_key=idem,
                )
                if not created:
                    GLOBAL_METRICS.duplicate_suppressed += 1
                    existing = self._db.list_tasks_for_orchestration(orchestration_id)
                    prior = next((t for t in existing if t.get("idempotency_key") == idem), None)
                    phase_outputs.append(
                        {
                            "task_id": prior["task_id"] if prior else task_id,
                            "duplicate_suppressed": True,
                            "skill_id": skill_id,
                        }
                    )
                    continue

                result = self._client.delegate_skill_sync(
                    from_agent_id=self.COORDINATOR_ID,
                    to_agent_id=agent_id,
                    skill_id=skill_id,
                    envelope=envelope.to_dict(),
                    delegation_chain=delegation_chain,
                    delegation_depth=depth,
                    fixture_token=A2A_OPS_TOKEN,
                    initiating_employee_id=initiating_employee_id,
                    orchestration_id=orchestration_id,
                    correlation_id=correlation_id,
                )
                status = "completed" if result.get("ok") else "failed"
                if result.get("ok"):
                    GLOBAL_METRICS.task_completed += 1
                else:
                    GLOBAL_METRICS.task_failed += 1
                self._db.update_task(
                    task_id,
                    status=status,
                    output_envelope=result,
                    a2a_remote_task_id=result.get("a2a_task_id"),
                    attempt_event={"transport": "a2a_jsonrpc", "result_ok": result.get("ok")},
                )
                phase_outputs.append({"task_id": task_id, "agent_id": agent_id, **result})

            step_results.append({"phase": step["phase"], "mode": step["mode"], "results": phase_outputs})

        denial_probe: dict[str, Any] | None = None
        if include_denial_probe:
            denial_probe = self._client.delegate_skill_sync(
                from_agent_id="AGENT-SYN-SECURITY",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_device_assessment",
                envelope=envelope.to_dict(),
                delegation_chain=["AGENT-SYN-SECURITY"],
                delegation_depth=2,
                fixture_token=A2A_OPS_TOKEN,
                initiating_employee_id=initiating_employee_id,
                orchestration_id=orchestration_id,
                correlation_id=correlation_id,
            )
            if not denial_probe.get("ok"):
                GLOBAL_METRICS.delegation_denied += 1

        agg = self._aggregate(step_results, denial_probe)
        status = "completed" if agg.get("operational_response_ready") else "partial"
        self._db.complete_orchestration(orchestration_id, status)
        return {
            "orchestration_id": orchestration_id,
            "correlation_id": correlation_id,
            "request_class": request_class,
            "plan": plan,
            "step_results": step_results,
            "denial_probe": denial_probe,
            "aggregated_response": agg,
            "passed": bool(agg.get("operational_response_ready")),
            "a2a_protocol_executed": True,
            "synthetic": True,
        }

    def _aggregate(self, step_results: list[dict[str, Any]], denial_probe: dict[str, Any] | None) -> dict[str, Any]:
        mcp_path = False
        specialist_failures = 0
        for step in step_results:
            for item in step.get("results", []):
                payload = item.get("result") if isinstance(item.get("result"), dict) else {}
                if item.get("ok") and payload.get("skill_id") == "endpoint_mcp_device_compliance":
                    if payload.get("protocol_executed"):
                        mcp_path = True
                if not item.get("ok", True) and not item.get("duplicate_suppressed"):
                    specialist_failures += 1
        procurement = next(
            (
                r
                for step in step_results
                for r in step.get("results", [])
                if (r.get("result") or {}).get("skill_id") == "procurement_requisition_prepare"
            ),
            None,
        )
        human_approval_required = False
        if procurement and procurement.get("ok"):
            nested = procurement.get("result")
            if isinstance(nested, dict):
                human_approval_required = bool(
                    nested.get("approval_required") or (nested.get("result") or {}).get("approval_required")
                )
            if human_approval_required:
                GLOBAL_METRICS.human_escalation += 1
        onward_denied = denial_probe is None or not denial_probe.get("ok", True)
        return {
            "operational_response_ready": mcp_path and specialist_failures < 3,
            "mcp_path_executed": mcp_path,
            "specialist_failures": specialist_failures,
            "human_approval_required": human_approval_required,
            "unauthorized_onward_delegation_denied": onward_denied if denial_probe else None,
            "protocol_completion_distinct_from_business_commit": True,
        }

    def exercise_duplicate_suppression(
        self,
        *,
        orchestration_id: str,
        initiating_employee_id: str,
        correlation_id: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        task_id = OrchestrationDatabase.new_task_id()
        created = self._db.record_task(
            task_id=task_id,
            orchestration_id=orchestration_id,
            delegated_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_device_assessment",
            correlation_id=correlation_id,
            initiating_employee_id=initiating_employee_id,
            status="suppressed",
            input_envelope={"idempotency_probe": True},
            delegation_depth=1,
            idempotency_key=idempotency_key,
        )
        if not created:
            GLOBAL_METRICS.duplicate_suppressed += 1
        return {"duplicate_suppressed": not created, "second_task_id": task_id}

    def recover_orchestration(self, orchestration_id: str) -> dict[str, Any]:
        record = self._db.get_orchestration(orchestration_id)
        if record is None:
            return {"ok": False, "reason_codes": ["ORCHESTRATION_NOT_FOUND"]}
        tasks = self._db.list_tasks_for_orchestration(orchestration_id)
        return {"ok": True, "orchestration": record, "tasks": tasks, "restart_recovery": True}