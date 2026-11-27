from __future__ import annotations

import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CANONICAL_DATASET = REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json"
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
SIMULATION_STATE = PACKAGE_ROOT / "simulation" / "device_state.json"


def resolve_simulation_state_path() -> Path:
    """
    Default shared simulation path for interactive/dev runs.
    Override with NOVA_INTUNE_SIMULATION_STATE_PATH for isolated scenario execution.
    """
    override = os.environ.get("NOVA_INTUNE_SIMULATION_STATE_PATH", "").strip()
    if override:
        return Path(override)
    return SIMULATION_STATE