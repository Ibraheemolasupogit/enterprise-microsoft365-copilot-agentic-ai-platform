"""Persona-based licensing model — 48-person synthetic enterprise."""

from __future__ import annotations

import json
from typing import Any

from business_transformation.paths import DATA_DIR, REPO_ROOT


def build_persona_licensing_matrix() -> dict[str, Any]:
    doc = json.loads((DATA_DIR / "persona_licensing.json").read_text(encoding="utf-8"))
    manifest = json.loads((REPO_ROOT / "enterprise/output/manifest.json").read_text(encoding="utf-8"))
    employees = int(manifest.get("counts", {}).get("employees", manifest.get("employees", 48)))
    if employees != 48:
        raise ValueError("synthetic enterprise population must remain 48")
    strategy = json.loads((DATA_DIR / "licensing_strategy.json").read_text(encoding="utf-8"))
    return {
        "milestone": "M23",
        "synthetic": True,
        "enterprise_population": employees,
        "population_note": "Hypothetical scaling scenarios labelled separately in sensitivity data",
        "licensing_strategy_ref": strategy.get("strategy_id"),
        "personas": doc.get("personas", []),
        "copilot_licences_assigned": 0,
        "copilot_users_authorized": 0,
        "distinction": "proposed_personas vs eligible vs authorized preserved",
    }