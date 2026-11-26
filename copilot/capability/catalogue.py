"""Copilot capability and entitlement catalogue — documentation-aligned, no pricing claims."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from copilot.paths import DATA_DIR


class CapabilityCatalogue:
    def __init__(self, data_dir: Path | None = None) -> None:
        data_dir = data_dir or DATA_DIR
        self._doc = json.loads((data_dir / "capability_catalogue.json").read_text(encoding="utf-8"))

    def assess_entitlements(self) -> dict[str, Any]:
        return {
            "synthetic": True,
            "evidence_class": "reference_architecture",
            "disclaimer": self._doc["disclaimer"],
            "documentation_sources": self._doc["documentation_sources"],
            "capabilities": self._doc["capabilities"],
            "consumption_models": self._doc["consumption_models"],
            "licensed_copilot_rollout_authorised": False,
            "note": "NOVA M2 Copilot gate failed — licensed Copilot remains design-only.",
        }