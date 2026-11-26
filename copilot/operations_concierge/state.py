"""Isolated M12 runtime state — never mutates M4 canonical dataset."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from copilot.operations_concierge.contracts import ApprovalRecord


@dataclass
class ConciergeRuntimeState:
    approvals: dict[str, ApprovalRecord] = field(default_factory=dict)
    approval_nonces: set[str] = field(default_factory=set)
    prepared_actions: dict[str, dict[str, Any]] = field(default_factory=dict)
    idempotency_registry: dict[str, str] = field(default_factory=dict)
    simulated_service_requests: list[dict[str, Any]] = field(default_factory=list)
    simulated_procurement_drafts: list[dict[str, Any]] = field(default_factory=list)

    def reset(self) -> None:
        self.approvals.clear()
        self.approval_nonces.clear()
        self.prepared_actions.clear()
        self.idempotency_registry.clear()
        self.simulated_service_requests.clear()
        self.simulated_procurement_drafts.clear()


RUNTIME_STATE = ConciergeRuntimeState()