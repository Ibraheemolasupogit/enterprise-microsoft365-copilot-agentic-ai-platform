"""Governed JSON-RPC handler — task get/cancel fail closed without task access assertions."""

from __future__ import annotations

import json
from typing import Any

from a2a.server.request_handlers.default_request_handler_v2 import DefaultRequestHandlerV2
from a2a.types.a2a_pb2 import CancelTaskRequest, GetTaskRequest, ListTasksRequest, ListTasksResponse, Task
from a2a.utils.errors import InvalidParamsError, UnsupportedOperationError

from multi_agent.security.task_access_envelope import TaskAccessAssertion, TaskAccessEnvelopeAuthority
from multi_agent.store.task_ownership_store import TaskOwnershipStore


class GovernedA2ARequestHandler(DefaultRequestHandlerV2):
    def __init__(
        self,
        *,
        agent_id: str,
        ownership_store: TaskOwnershipStore,
        task_access_authority: TaskAccessEnvelopeAuthority | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._agent_id = agent_id
        self._ownership = ownership_store
        self._task_access = task_access_authority or TaskAccessEnvelopeAuthority()
        self._task_access_header = self._load_task_access_header_name()

    @staticmethod
    def _load_task_access_header_name() -> str:
        from multi_agent.paths import DATA_DIR

        auth = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))
        return auth["headers"]["task_access_assertion"]

    def _header_lookup(self, headers: dict[str, str], name: str) -> str | None:
        lowered = {k.lower(): v for k, v in headers.items()}
        return lowered.get(name.lower())

    def _extract_task_access_wire(self, context) -> dict[str, Any] | None:
        headers = dict(context.state.get("headers", {}))
        raw = self._header_lookup(headers, self._task_access_header)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _authorise(
        *,
        wire: dict[str, Any] | None,
        task_access: TaskAccessEnvelopeAuthority,
        ownership: TaskOwnershipStore,
        a2a_task_id: str,
        agent_id: str,
        operation: str,
    ) -> TaskAccessAssertion:
        if wire is None:
            raise InvalidParamsError(message="TASK_ACCESS_ASSERTION_REQUIRED")
        ok, reasons = task_access.verify(wire, a2a_task_id=a2a_task_id, agent_id=agent_id, operation=operation)
        if not ok:
            raise InvalidParamsError(message=",".join(reasons))
        assertion = TaskAccessAssertion.from_wire_dict(wire)
        record = ownership.get(a2a_task_id)
        if record is None:
            raise InvalidParamsError(message="TASK_OWNERSHIP_NOT_REGISTERED")
        if record["initiating_employee_id"] != assertion.initiating_employee_id:
            raise InvalidParamsError(message="TASK_ACCESS_FORBIDDEN")
        if record["agent_id"] != agent_id:
            raise InvalidParamsError(message="TASK_ACCESS_AGENT_MISMATCH")
        return assertion

    async def on_get_task(self, params: GetTaskRequest, context) -> Task | None:
        wire = self._extract_task_access_wire(context)
        if wire is None:
            raise InvalidParamsError(message="TASK_ACCESS_ASSERTION_REQUIRED")
        operation = str(wire.get("operation") or "get_task")
        if operation not in ("get_task", "get_task_artifacts"):
            raise InvalidParamsError(message="TASK_ACCESS_OPERATION_MISMATCH")
        self._authorise(
            wire=wire,
            task_access=self._task_access,
            ownership=self._ownership,
            a2a_task_id=params.id,
            agent_id=self._agent_id,
            operation=operation,
        )
        task = await super().on_get_task(params, context)
        if task is not None and operation == "get_task":
            task.ClearField("artifacts")
        return task

    async def on_cancel_task(self, params: CancelTaskRequest, context) -> Task | None:
        wire = self._extract_task_access_wire(context)
        self._authorise(
            wire=wire,
            task_access=self._task_access,
            ownership=self._ownership,
            a2a_task_id=params.id,
            agent_id=self._agent_id,
            operation="cancel_task",
        )
        record = self._ownership.get(params.id)
        result = await super().on_cancel_task(params, context)
        if result is not None:
            self._ownership.mark_cancellation_acknowledged(params.id)
        if record and record.get("business_committed") and result is not None:
            if result.status.HasField("message"):
                pass
        return result

    async def on_list_tasks(self, params: ListTasksRequest, context) -> ListTasksResponse:
        raise UnsupportedOperationError(message="TASK_LIST_NOT_AUTHORISED")