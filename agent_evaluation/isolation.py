"""Isolated runtime directories for concurrent evaluation workers."""

from __future__ import annotations

import os
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from agent_evaluation.paths import RUNTIME_DIR


@contextmanager
def isolated_evaluation_worker(*, worker_id: str | None = None) -> Iterator[dict[str, str]]:
    """
    Route mutable runtime stores to a per-worker directory.
    Subprocesses inherit these environment variables when spawned under the context.
    """
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    wid = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
    root = Path(tempfile.mkdtemp(prefix=f"nova-eval-{wid}-", dir=RUNTIME_DIR))
    env = {
        "NOVA_INTUNE_SIMULATION_STATE_PATH": str(root / "intune_device_state.json"),
        "NOVA_INTEGRATION_WORKFLOW_DB": str(root / "integration_workflow.db"),
        "NOVA_DURABLE_OPS_DB": str(root / "durable_operations.db"),
        "NOVA_A2A_ORCHESTRATION_DB": str(root / "orchestration.db"),
        "NOVA_DYNAMICS_DB": str(root / "dynamics.db"),
        "NOVA_SF_DB": str(root / "salesforce.db"),
    }
    previous = {k: os.environ.get(k) for k in env}
    for key, value in env.items():
        os.environ[key] = value
    try:
        yield {"worker_id": wid, "root": str(root), **env}
    finally:
        for key, old in previous.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old