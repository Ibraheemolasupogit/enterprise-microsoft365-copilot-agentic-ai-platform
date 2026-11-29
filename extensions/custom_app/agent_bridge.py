"""Bridge governed Operations Concierge and multi-agent orchestration for the M26 UI."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from copilot.operations_concierge.orchestration import OperationsConciergeOrchestrator
from extensions.custom_app.auth import AppIdentity
from extensions.custom_app.runtime_settings import load_runtime_settings


def _persona_for_identity(identity: AppIdentity) -> str:
    role = identity.concierge_role_id or "ROLE-EMPLOYEE"
    if role == "ROLE-HELPDESK":
        return "helpdesk_analyst"
    if role in {"ROLE-EXEC-OPS", "ROLE-FINANCE-ANALYST"}:
        return "executive_observer"
    return "clinical_employee"


class AgentWorkspaceBridge:
    """Runs real deterministic orchestration; labels execution mode honestly."""

    def __init__(self) -> None:
        self._concierge = OperationsConciergeOrchestrator()
        self._multi_agent_db: Path | None = None
        self._pool = None

    def configure_multi_agent(self, db_path: Path) -> None:
        self._multi_agent_db = db_path

    def handle_agent_message(
        self,
        *,
        message: str,
        identity: AppIdentity,
        correlation_id: str | None = None,
        use_multi_agent: bool | None = None,
    ) -> dict[str, Any]:
        correlation_id = correlation_id or f"CORR-M26-{uuid.uuid4().hex[:10].upper()}"
        persona = _persona_for_identity(identity)
        lowered = message.lower()

        if use_multi_agent is None:
            use_multi_agent = "laptop" in lowered and ("failed" in lowered or "failure" in lowered)

        trace: list[dict[str, Any]] = []
        execution_mode = "deterministic_agent_execution"

        if use_multi_agent and self._multi_agent_db:
            from multi_agent.a2a.server_pool import SpecialistServerPool
            from multi_agent.orchestration.engine import MultiAgentOrchestrator

            pool = SpecialistServerPool()
            pool.start()
            try:
                orch = MultiAgentOrchestrator(self._multi_agent_db)
                outcome = orch.run_orchestration(
                    message=message,
                    initiating_employee_id=identity.employee_id or "STAFF-SYN-00007",
                    correlation_id=correlation_id,
                )
                trace.append(
                    {
                        "phase": "coordinator",
                        "agent_id": "AGENT-SYN-OPS",
                        "detail": {"request_class": outcome.get("request_class")},
                    }
                )
                for step in outcome.get("step_results") or []:
                    for row in step.get("results") or []:
                        nested = row.get("result") if isinstance(row.get("result"), dict) else row
                        trace.append(
                            {
                                "phase": "a2a_delegation",
                                "agent_id": nested.get("agent_id") or row.get("agent_id"),
                                "skill_id": nested.get("skill_id"),
                                "status": "ok" if row.get("ok") else "failed",
                                "mcp_tool": nested.get("mcp_tool"),
                            }
                        )
                        if nested.get("skill_id") == "endpoint_mcp_device_compliance":
                            trace.append({"phase": "mcp_tool", "detail": nested})
                agg = outcome.get("aggregated_response") or {}
                reply = (
                    "Clinical laptop failure workflow completed with MCP compliance path."
                    if agg.get("operational_response_ready")
                    else "Multi-agent orchestration completed with partial results."
                )
                return {
                    "ok": True,
                    "correlation_id": correlation_id,
                    "selected_agent": "AGENT-SYN-OPS",
                    "execution_mode": execution_mode,
                    "deterministic": True,
                    "synthetic": True,
                    "reply": reply,
                    "orchestration_id": outcome.get("orchestration_id"),
                    "action_trace": trace,
                    "raw_orchestration": outcome,
                }
            finally:
                pool.shutdown()
        else:
            result = self._concierge.handle_turn(message=message, persona_key=persona)
            trace.extend(result.action_trace or [])
            for step in result.steps:
                trace.append({"phase": "orchestration_step", "step_id": step.step_id, "outcome": step.outcome, "detail": step.detail})
            if result.tool_result and getattr(result.tool_result, "approval", None):
                ap = result.tool_result.approval
                trace.append(
                    {
                        "phase": "human_approval_required",
                        "approval_id": ap.approval_id,
                        "status": ap.status,
                    }
                )
            transcript_text = ""
            for turn in result.transcript or []:
                if turn.get("role") == "assistant":
                    transcript_text = str(turn.get("content", ""))
            return {
                "ok": True,
                "correlation_id": correlation_id,
                "selected_agent": OperationsConciergeOrchestrator.AGENT_ID,
                "execution_mode": execution_mode,
                "deterministic": True,
                "synthetic": True,
                "reply": transcript_text or "Request processed.",
                "intent": result.intent,
                "action_trace": trace,
                "tool_result": result.tool_result.to_dict() if result.tool_result else None,
            }

    def serialise_trace_for_ui(self, payload: dict[str, Any]) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for item in payload.get("action_trace") or []:
            rows.append(
                {
                    "phase": str(item.get("phase", "")),
                    "detail": json.dumps({k: v for k, v in item.items() if k != "phase"}, sort_keys=True)[:500],
                }
            )
        return rows