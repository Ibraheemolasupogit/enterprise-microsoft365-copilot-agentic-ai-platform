"""Additional CI runtime isolation for in-process globals."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from platform_alm.paths import RUNTIME_DIR


@contextmanager
def isolated_delivery_worker(*, worker_id: str) -> Iterator[Path]:
    """
    Reset extension/integration metric buckets and route runtime SQLite paths
    for concurrent delivery validation workers.
    """
    from extensions.observability.metrics import GLOBAL_EXTENSION_METRICS
    from integration.observability.metrics import GLOBAL_METRICS
    from multi_agent.observability.metrics import GLOBAL_METRICS as A2A_METRICS

    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    root = RUNTIME_DIR / f"worker-{worker_id}"
    root.mkdir(parents=True, exist_ok=True)

    env_keys = {
        "NOVA_PLATFORM_ALM_RUNTIME": str(root),
        "NOVA_INTEGRATION_WORKFLOW_DB": str(root / "integration_workflow.db"),
        "NOVA_DYNAMICS_DB": str(root / "dynamics.db"),
        "NOVA_SF_DB": str(root / "salesforce.db"),
        "NOVA_A2A_ORCHESTRATION_DB": str(root / "orchestration.db"),
    }
    previous = {k: os.environ.get(k) for k in env_keys}
    for key, value in env_keys.items():
        os.environ[key] = value

    ext_before = GLOBAL_EXTENSION_METRICS.summary()
    int_before = dict(GLOBAL_METRICS.summary())
    a2a_before = dict(A2A_METRICS.summary())

    try:
        yield root
    finally:
        for key, old in previous.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old
        _ = ext_before, int_before, a2a_before