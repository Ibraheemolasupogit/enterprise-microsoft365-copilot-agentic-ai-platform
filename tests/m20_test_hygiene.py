"""Reset shared runtime after M20 tests so later modules are not polluted."""

from __future__ import annotations

import json
import os
from pathlib import Path

from copilot.operations_concierge.state import RUNTIME_STATE

_POLICY_PATH = Path(__file__).resolve().parents[1] / "agent_evaluation" / "data" / "evaluation_threshold_policy.json"
_CANONICAL_CASE_PASS_MINIMUM = 0.85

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
    if _POLICY_PATH.is_file():
        policy = json.loads(_POLICY_PATH.read_text(encoding="utf-8"))
        for entry in policy.get("thresholds", []):
            if entry.get("metric_id") == "case_pass_rate":
                entry["minimum"] = _CANONICAL_CASE_PASS_MINIMUM
        _POLICY_PATH.write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")