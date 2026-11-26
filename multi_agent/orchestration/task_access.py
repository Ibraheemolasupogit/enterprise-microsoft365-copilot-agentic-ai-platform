"""Orchestration task ownership checks — distinct from A2A remote task identifiers."""

from __future__ import annotations

from multi_agent.store.database import OrchestrationDatabase


def authorise_task_access(
    db: OrchestrationDatabase,
    *,
    task_id: str,
    initiating_employee_id: str,
) -> tuple[bool, list[str]]:
    row = db.get_task(task_id)
    if row is None:
        return False, ["TASK_NOT_FOUND"]
    if row["initiating_employee_id"] != initiating_employee_id:
        return False, ["TASK_ACCESS_FORBIDDEN"]
    return True, []