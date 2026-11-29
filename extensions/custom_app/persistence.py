"""SQLite and ephemeral state paths for container runtime — single-replica only."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from extensions.custom_app.runtime_settings import load_runtime_settings
from extensions.paths import REPO_ROOT


@dataclass(frozen=True)
class PersistenceLayout:
    workflow_db: Path
    orchestration_db: Path
    durable_ops_db: Path
    ephemeral: bool
    replica_safe: bool
    notes: str

    def apply_env(self) -> None:
        os.environ.setdefault("NOVA_INTEGRATION_WORKFLOW_DB", str(self.workflow_db))
        os.environ.setdefault("NOVA_A2A_ORCHESTRATION_DB", str(self.orchestration_db))
        os.environ.setdefault("NOVA_DURABLE_OPS_DB", str(self.durable_ops_db))


def resolve_persistence(*, force_ephemeral: bool | None = None) -> PersistenceLayout:
    settings = load_runtime_settings()
    ephemeral = force_ephemeral if force_ephemeral is not None else settings.is_cloud
    if ephemeral:
        base = settings.data_dir / "sqlite"
        base.mkdir(parents=True, exist_ok=True)
        return PersistenceLayout(
            workflow_db=base / "integration_workflow.db",
            orchestration_db=base / "orchestration_store.db",
            durable_ops_db=base / "durable_operations.db",
            ephemeral=True,
            replica_safe=False,
            notes="Cloud/temporary deployment uses container-local SQLite; not durable across revision replacement or scale-out.",
        )
    return PersistenceLayout(
        workflow_db=REPO_ROOT / "integration/runtime/integration_workflow.db",
        orchestration_db=REPO_ROOT / "multi_agent/runtime/orchestration_store.db",
        durable_ops_db=REPO_ROOT / "integration/runtime/durable_operations.db",
        ephemeral=False,
        replica_safe=False,
        notes="Default local paths; single writer assumed.",
    )