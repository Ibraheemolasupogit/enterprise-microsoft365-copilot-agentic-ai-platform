"""Reset shared runtime after M20 tests so later modules are not polluted."""

from __future__ import annotations

import os

from copilot.operations_concierge.state import RUNTIME_STATE

_ISOLATION_ENV_KEYS = (
    "NOVA_INTUNE_SIMULATION_STATE_PATH",
    "NOVA_INTEGRATION_WORKFLOW_DB",
    "NOVA_DURABLE_OPS_DB",
    "NOVA_A2A_ORCHESTRATION_DB",
    "NOVA_DYNAMICS_DB",
    "NOVA_SF_DB",
)


def reset_after_m20_tests() -> None:
    RUNTIME_STATE.reset()
    for key in _ISOLATION_ENV_KEYS:
        os.environ.pop(key, None)
    os.environ.pop("NOVA_EVALUATION_THRESHOLD_POLICY", None)