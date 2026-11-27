"""Isolate mutable runtime state during security assurance execution."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from security_assurance.paths import RUNTIME_DIR


@contextmanager
def isolated_intune_simulation(*, state_file: Path | None = None) -> Iterator[Path]:
    """
    Route Intune DeviceSimulationState to an isolated file so assurance scenarios
    do not contaminate the default simulation path used by regression tests.
    """
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    isolated = state_file or (RUNTIME_DIR / "intune_device_state_isolated.json")
    if isolated.exists():
        isolated.unlink()
    previous = os.environ.get("NOVA_INTUNE_SIMULATION_STATE_PATH")
    os.environ["NOVA_INTUNE_SIMULATION_STATE_PATH"] = str(isolated)
    try:
        yield isolated
    finally:
        if previous is None:
            os.environ.pop("NOVA_INTUNE_SIMULATION_STATE_PATH", None)
        else:
            os.environ["NOVA_INTUNE_SIMULATION_STATE_PATH"] = previous