"""Process-wide task ownership store handle."""

from __future__ import annotations

from multi_agent.paths import RUNTIME_DIR
from multi_agent.store.task_ownership_store import TaskOwnershipStore

TASK_OWNERSHIP_STORE = TaskOwnershipStore(RUNTIME_DIR / "task_ownership.db")