"""A2A client delegation across HTTP transport boundaries."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from a2a.client import ClientFactory, create_client
from a2a.client.client import ClientCallContext, ClientConfig
from a2a.client.interceptors import AfterArgs, BeforeArgs, ClientCallInterceptor
from a2a.helpers.proto_helpers import get_text_parts, new_text_message
from a2a.types.a2a_pb2 import CancelTaskRequest, GetTaskRequest, Role, SendMessageRequest, TaskState

from multi_agent.observability.audit import GLOBAL_ORCHESTRATION_AUDIT
from multi_agent.observability.metrics import GLOBAL_METRICS
from multi_agent.paths import DATA_DIR
from multi_agent.registry.governed_registry import GovernedAgentRegistry
from multi_agent.security.delegation_envelope import DelegationAssertion, DelegationEnvelopeAuthority
from multi_agent.security.task_access_envelope import TaskAccessEnvelopeAuthority
from multi_agent.security.delegation_guard import DelegationGuard
from multi_agent.security.runtime_bootstrap import ensure_delegation_signing_key


class DelegationHeaderInterceptor(ClientCallInterceptor):
    def __init__(self, headers: dict[str, str]) -> None:
        self._headers = headers

    async def before(self, args: BeforeArgs) -> None:
        if args.context is None:
            args.context = ClientCallContext()
        if args.context.service_parameters is None:
            args.context.service_parameters = {}
        args.context.service_parameters.update(self._headers)

    async def after(self, args: AfterArgs) -> None:
        return


READ_SKILL_RETRY = frozenset(
    {
        "endpoint_device_assessment",
        "policy_knowledge_query",
        "healthcare_case_sla_assessment",
        "partner_service_coordination",
        "security_posture_assessment",
    }
)


class A2ADelegationClient:
    """Discovers specialist Agent Cards and delegates skill execution tasks."""

    def __init__(self) -> None:
        ensure_delegation_signing_key()
        self._guard = DelegationGuard()
        self._registry = GovernedAgentRegistry()
        self._headers = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))["headers"]
        self._envelope = DelegationEnvelopeAuthority()
        self._task_access = TaskAccessEnvelopeAuthority()

    def build_auth_headers(
        self,
        *,
        fixture_token: str,
        initiating_employee_id: str,
        orchestration_id: str,
        correlation_id: str,
        delegation_depth: int,
    ) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {fixture_token}",
            self._headers["initiating_user"]: initiating_employee_id,
            self._headers["coordinating_agent"]: self._guard.coordinator_id,
            self._headers["correlation_id"]: correlation_id,
            self._headers["orchestration_id"]: orchestration_id,
            self._headers["delegation_depth"]: str(delegation_depth),
        }

    def _task_access_headers(
        self,
        delegation: DelegationAssertion,
        *,
        a2a_task_id: str,
        operation: str,
        base_headers: dict[str, str],
    ) -> dict[str, str]:
        access = self._task_access.issue_from_delegation(
            delegation, a2a_task_id=a2a_task_id, operation=operation  # type: ignore[arg-type]
        )
        header_name = self._headers.get("task_access_assertion", "X-NOVA-Task-Access-Assertion")
        return {
            **base_headers,
            header_name: json.dumps(access.to_wire_dict(), sort_keys=True),
        }

    async def discover(self, agent_id: str) -> dict[str, Any]:
        result = await self._registry.discover_and_validate(agent_id)
        GLOBAL_ORCHESTRATION_AUDIT.record("agent_discovery", result)
        return result

    async def delegate_skill(
        self,
        *,
        from_agent_id: str,
        to_agent_id: str,
        skill_id: str,
        envelope: dict[str, Any],
        delegation_chain: list[str],
        delegation_depth: int,
        fixture_token: str,
        initiating_employee_id: str,
        orchestration_id: str,
        correlation_id: str,
        timeout_seconds: float = 30.0,
        include_delegation_assertion: bool = True,
        delegation_assertion_override: dict[str, Any] | None = None,
        poll_until_terminal: bool = True,
    ) -> dict[str, Any]:
        ok, reasons = self._guard.validate_delegation(
            from_agent_id=from_agent_id,
            to_agent_id=to_agent_id,
            skill_id=skill_id,
            depth=delegation_depth,
            delegation_chain=delegation_chain,
        )
        if not ok:
            GLOBAL_METRICS.delegation_denied += 1
            GLOBAL_ORCHESTRATION_AUDIT.record(
                "delegation_denied",
                {"to_agent_id": to_agent_id, "skill_id": skill_id, "reason_codes": reasons},
            )
            return {"ok": False, "reason_codes": reasons, "a2a_protocol_executed": False}

        endpoint = self._guard.resolve_endpoint(to_agent_id)
        if not endpoint:
            GLOBAL_METRICS.delegation_denied += 1
            return {"ok": False, "reason_codes": ["NO_APPROVED_ENDPOINT"], "a2a_protocol_executed": False}

        discovery = await self.discover(to_agent_id)
        if not discovery.get("ok"):
            GLOBAL_METRICS.delegation_denied += 1
            return {
                "ok": False,
                "reason_codes": discovery.get("reason_codes", []),
                "a2a_protocol_executed": discovery.get("protocol_executed", False),
            }

        headers = self.build_auth_headers(
            fixture_token=fixture_token,
            initiating_employee_id=initiating_employee_id,
            orchestration_id=orchestration_id,
            correlation_id=correlation_id,
            delegation_depth=delegation_depth,
        )
        interceptor = DelegationHeaderInterceptor(headers)
        client = await create_client(
            endpoint,
            client_config=ClientConfig(streaming=False, polling=True),
            interceptors=[interceptor],
            resolver_http_kwargs={"headers": headers},
        )
        resource_scope = {k: envelope.get(k) for k in ("device_id", "case_id", "partner_org_id") if envelope.get(k)}
        delegation_assertion = self._envelope.issue(
            initiating_employee_id=initiating_employee_id,
            coordinating_agent_id=from_agent_id,
            receiving_agent_id=to_agent_id,
            skill_id=skill_id,
            resource_scope=resource_scope,
            correlation_id=correlation_id,
            orchestration_id=orchestration_id,
            delegation_depth=delegation_depth,
            delegation_chain=delegation_chain,
            fixture_token=fixture_token,
        )
        delegation_for_access = (
            DelegationAssertion.from_wire_dict(delegation_assertion_override)
            if delegation_assertion_override is not None
            else delegation_assertion
        )
        payload: dict[str, Any] = {"skill_id": skill_id, "envelope": envelope}
        if include_delegation_assertion:
            payload["delegation_assertion"] = (
                delegation_assertion_override
                if delegation_assertion_override is not None
                else delegation_assertion.to_wire_dict()
            )
        req = SendMessageRequest()
        req.message.CopyFrom(
            new_text_message(json.dumps(payload, sort_keys=True), role=Role.ROLE_USER)
        )
        req.configuration.return_immediately = True
        GLOBAL_METRICS.a2a_messages += 1
        remote_task_id = None
        call_context = ClientCallContext(timeout=timeout_seconds, service_parameters=dict(headers))
        attempts = 1 if skill_id not in READ_SKILL_RETRY else 2
        try:
            for attempt in range(attempts):
                try:
                    async for event in client.send_message(req, context=call_context):
                        if event.HasField("task"):
                            remote_task_id = event.task.id
                    break
                except Exception as exc:  # noqa: BLE001
                    if attempt + 1 >= attempts or skill_id not in READ_SKILL_RETRY:
                        raise
                    GLOBAL_METRICS.read_retry += 1
                    await asyncio.sleep(0.05)
                    delegation_assertion = self._envelope.issue(
                        initiating_employee_id=initiating_employee_id,
                        coordinating_agent_id=from_agent_id,
                        receiving_agent_id=to_agent_id,
                        skill_id=skill_id,
                        resource_scope=resource_scope,
                        correlation_id=correlation_id,
                        orchestration_id=orchestration_id,
                        delegation_depth=delegation_depth,
                        delegation_chain=delegation_chain,
                        fixture_token=fixture_token,
                    )
                    payload["delegation_assertion"] = delegation_assertion.to_wire_dict()
                    req = SendMessageRequest()
                    req.message.CopyFrom(
                        new_text_message(json.dumps(payload, sort_keys=True), role=Role.ROLE_USER)
                    )
                    req.configuration.return_immediately = True
            if remote_task_id and not poll_until_terminal:
                await client.close()
                return {
                    "ok": True,
                    "a2a_task_id": remote_task_id,
                    "a2a_protocol_executed": True,
                    "endpoint": endpoint,
                    "delegation_assertion_wire": payload.get("delegation_assertion"),
                    "delegation_assertion": delegation_for_access,
                    "headers": dict(headers),
                    "correlation_id": correlation_id,
                    "orchestration_id": orchestration_id,
                }
            if remote_task_id:
                for _ in range(50):
                    gt = GetTaskRequest()
                    gt.id = remote_task_id
                    poll_headers = self._task_access_headers(
                        delegation_for_access,
                        a2a_task_id=remote_task_id,
                        operation="get_task",
                        base_headers=dict(headers),
                    )
                    poll_context = ClientCallContext(
                        timeout=timeout_seconds, service_parameters=poll_headers
                    )
                    task = await client.get_task(gt, context=poll_context)
                    if task.status.state in (
                        TaskState.TASK_STATE_COMPLETED,
                        TaskState.TASK_STATE_FAILED,
                        TaskState.TASK_STATE_REJECTED,
                        TaskState.TASK_STATE_CANCELED,
                    ):
                        output: dict[str, Any] = {
                            "ok": task.status.state == TaskState.TASK_STATE_COMPLETED,
                            "a2a_task_id": remote_task_id,
                            "a2a_protocol_executed": True,
                            "task_state": TaskState.Name(task.status.state),
                            "endpoint": endpoint,
                            "delegation_assertion_wire": payload.get("delegation_assertion"),
                            "correlation_id": correlation_id,
                            "orchestration_id": orchestration_id,
                        }
                        if task.status.HasField("message"):
                            text = "".join(get_text_parts(task.status.message.parts))
                            try:
                                output["result"] = json.loads(text)
                            except json.JSONDecodeError:
                                output["result"] = {"raw": text}
                        if task.artifacts:
                            output["artifact_count"] = len(task.artifacts)
                        GLOBAL_METRICS.delegation_success += 1
                        if skill_id == "endpoint_mcp_device_compliance":
                            GLOBAL_METRICS.mcp_invocations += 1
                        GLOBAL_ORCHESTRATION_AUDIT.record("a2a_delegation_complete", output)
                        await client.close()
                        return output
                    await asyncio.sleep(0.1)
            GLOBAL_METRICS.specialist_timeout += 1
            await client.close()
            return {"ok": False, "reason_codes": ["SPECIALIST_TIMEOUT"], "a2a_protocol_executed": True}
        except Exception as exc:  # noqa: BLE001
            GLOBAL_METRICS.task_failed += 1
            await client.close()
            return {
                "ok": False,
                "reason_codes": ["A2A_TRANSPORT_ERROR"],
                "detail": f"{type(exc).__name__}: {exc}",
                "a2a_protocol_executed": True,
            }

    def delegate_skill_sync(self, **kwargs: Any) -> dict[str, Any]:
        return asyncio.run(self.delegate_skill(**kwargs))

    async def begin_delegate_skill(
        self,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send delegation and return remote task id without polling terminal state."""
        kwargs = dict(kwargs)
        timeout_seconds = kwargs.pop("timeout_seconds", 30.0)
        result = await self.delegate_skill(timeout_seconds=timeout_seconds, **kwargs)
        if result.get("a2a_task_id"):
            return result
        return result

    async def get_task_with_access(
        self,
        *,
        endpoint: str,
        a2a_task_id: str,
        delegation: DelegationAssertion,
        headers: dict[str, str],
        operation: str = "get_task",
    ) -> dict[str, Any]:
        client = await create_client(
            endpoint,
            client_config=ClientConfig(streaming=False, polling=True),
            resolver_http_kwargs={"headers": headers},
        )
        try:
            access_headers = self._task_access_headers(
                delegation, a2a_task_id=a2a_task_id, operation=operation, base_headers=headers
            )
            gt = GetTaskRequest()
            gt.id = a2a_task_id
            ctx = ClientCallContext(service_parameters=access_headers)
            task = await client.get_task(gt, context=ctx)
            return {
                "ok": True,
                "task_state": TaskState.Name(task.status.state),
                "artifact_count": len(task.artifacts),
            }
        finally:
            await client.close()

    async def cancel_task_with_access(
        self,
        *,
        endpoint: str,
        a2a_task_id: str,
        delegation: DelegationAssertion,
        headers: dict[str, str],
    ) -> dict[str, Any]:
        client = await create_client(
            endpoint,
            client_config=ClientConfig(streaming=False, polling=True),
            resolver_http_kwargs={"headers": headers},
        )
        try:
            access_headers = self._task_access_headers(
                delegation, a2a_task_id=a2a_task_id, operation="cancel_task", base_headers=headers
            )
            req = CancelTaskRequest()
            req.id = a2a_task_id
            ctx = ClientCallContext(service_parameters=access_headers)
            task = await client.cancel_task(req, context=ctx)
            return {"ok": True, "task_state": TaskState.Name(task.status.state)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}
        finally:
            await client.close()