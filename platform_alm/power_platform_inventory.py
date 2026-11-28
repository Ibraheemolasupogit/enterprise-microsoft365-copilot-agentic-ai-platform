"""Power Platform solution inventory — reference descriptors, not native exports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from platform_alm.paths import DATA_DIR, REPO_ROOT


def load_inventory() -> dict[str, Any]:
    return json.loads((DATA_DIR / "power_platform_solutions.json").read_text(encoding="utf-8"))


def validate_dependencies() -> dict[str, Any]:
    inv = load_inventory()
    errors: list[str] = []
    seen: set[str] = set()

    for solution in inv.get("solutions", []):
        sid = solution["solution_id"]
        if sid in seen:
            errors.append(f"DUPLICATE_SOLUTION:{sid}")
        seen.add(sid)
        for dep in solution.get("dependencies", []):
            if not any(s["solution_id"] == dep for s in inv.get("solutions", [])):
                errors.append(f"MISSING_DEPENDENCY:{sid}->{dep}")

        for component in solution.get("components", []):
            path = REPO_ROOT / component
            if not path.exists():
                errors.append(f"MISSING_COMPONENT:{component}")

    return {
        "passed": not errors,
        "errors": errors,
        "publisher": inv.get("publisher"),
        "native_solution_export_validated": False,
        "reference_descriptors_only": True,
    }