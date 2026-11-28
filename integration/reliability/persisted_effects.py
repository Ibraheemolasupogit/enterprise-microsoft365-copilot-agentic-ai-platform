"""Measure durable M13 workflow effects — M13 remains authoritative over journal hints."""

from __future__ import annotations

from dataclasses import dataclass

from power_platform.store.database import WorkflowDatabase


@dataclass
class MutationEffectSnapshot:
    service_requests: int
    integration_events: int
    action_requests: int


@dataclass
class MutationEffectDelta:
    business_records: int
    integration_events: int
    idempotency_records: int


def snapshot_effects(db: WorkflowDatabase) -> MutationEffectSnapshot:
    return MutationEffectSnapshot(
        service_requests=db.count_rows("nova_servicerequest"),
        integration_events=db.count_rows("nova_integrationevent"),
        action_requests=db.count_rows("nova_actionrequest"),
    )


def delta_effects(before: MutationEffectSnapshot, after: MutationEffectSnapshot) -> MutationEffectDelta:
    return MutationEffectDelta(
        business_records=max(0, after.service_requests - before.service_requests),
        integration_events=max(0, after.integration_events - before.integration_events),
        idempotency_records=max(0, after.action_requests - before.action_requests),
    )


def approval_consumed(db: WorkflowDatabase, approval_id: str) -> int:
    record = db.get_approval(approval_id)
    if not record:
        return 0
    return 1 if record.status == "consumed" else 0