"""Resolve evaluation threshold policy path with optional test isolation."""

from __future__ import annotations

import os
from pathlib import Path

from agent_evaluation.paths import DATA_DIR

_ENV_POLICY = "NOVA_EVALUATION_THRESHOLD_POLICY"


def resolve_threshold_policy_path() -> Path:
    override = os.environ.get(_ENV_POLICY, "").strip()
    if override:
        path = Path(override)
        if not path.is_file():
            raise FileNotFoundError(f"evaluation policy override not found: {path}")
        return path
    return DATA_DIR / "evaluation_threshold_policy.json"