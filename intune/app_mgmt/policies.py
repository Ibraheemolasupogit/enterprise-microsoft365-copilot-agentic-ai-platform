"""Application assignment and endpoint security configuration (design-time)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from intune.paths import DATA_DIR


class ApplicationManagementCatalogue:
    def __init__(self, data_dir: Path | None = None) -> None:
        data_dir = data_dir or DATA_DIR
        self._raw = json.loads((data_dir / "application_policies.json").read_text(encoding="utf-8"))

    def assignment_policies(self) -> list[dict[str, Any]]:
        return list(self._raw.get("assignment_policies", []))

    def deployment_rings(self) -> list[dict[str, Any]]:
        return list(self._raw.get("deployment_rings", []))

    def update_management(self) -> dict[str, Any]:
        return dict(self._raw.get("update_management", {}))

    def endpoint_security_configurations(self) -> list[dict[str, Any]]:
        return list(self._raw.get("endpoint_security_configurations", []))