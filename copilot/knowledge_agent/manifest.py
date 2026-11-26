"""Local declarative agent package validation (structural checks; not official JSON Schema)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from copilot.paths import AGENT_PACKAGE_DIR

REQUIRED_DECLARATIVE_FIELDS = ("version", "name", "description", "instructions", "conversation_starters", "capabilities")
REQUIRED_TEAMS_FIELDS = ("$schema", "manifestVersion", "version", "id", "name", "description", "accentColor", "bots")
SUPPORTED_CAPABILITY_TYPES = {"OneDriveAndSharePoint", "GraphConnectors", "WebSearch"}
DECLARATIVE_SCHEMA_REF = "https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.0/schema.json"
TEAMS_SCHEMA_REF = "https://developer.microsoft.com/json-schemas/teams/v1.19/MicrosoftTeams.schema.json"
DECLARATIVE_VERSION_EXPECTED = "v1.0"
TEAMS_MANIFEST_VERSION_EXPECTED = "1.19"

REMAINING_OFFICIAL_VALIDATION = [
    "Download and apply declarative agent JSON Schema (v1.0) via jsonschema or Agents Toolkit validate",
    "Download and apply Microsoft Teams manifest JSON Schema (v1.19)",
    "Validate SharePoint capability item IDs and URLs against live tenant inventory",
    "Agents Toolkit / Partner Center package submission validation",
    "Entra app registration and admin consent alignment",
]


@dataclass
class ManifestValidationResult:
    structural_validation_passed: bool
    official_json_schema_validated: bool
    status_label: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    inventory: dict[str, Any] = field(default_factory=dict)
    referenced_schema_versions: dict[str, str] = field(default_factory=dict)
    official_schema_sources: dict[str, str] = field(default_factory=dict)
    remaining_validation_requirements: list[str] = field(default_factory=list)

    @property
    def schema_validated(self) -> bool:
        """Deprecated alias — only official JSON Schema validation may set this true (never in M11 local checks)."""
        return self.official_json_schema_validated

    @property
    def locally_tested(self) -> bool:
        return self.structural_validation_passed

    def to_dict(self) -> dict[str, Any]:
        return {
            "structural_validation_passed": self.structural_validation_passed,
            "official_json_schema_validated": self.official_json_schema_validated,
            "schema_validated": self.official_json_schema_validated,
            "status_label": self.status_label,
            "errors": self.errors,
            "warnings": self.warnings,
            "inventory": self.inventory,
            "referenced_schema_versions": self.referenced_schema_versions,
            "official_schema_sources": self.official_schema_sources,
            "remaining_validation_requirements": self.remaining_validation_requirements,
            "validation_evidence": "local_structural_checks_only",
            "tenant_deployment_performed": False,
            "reference_configuration_only": not self.official_json_schema_validated,
        }


class DeclarativeAgentPackageValidator:
    """Package layout and required-field checks aligned to Agents Toolkit conventions (local only)."""

    def __init__(self, package_root: Path | None = None) -> None:
        self._root = package_root or AGENT_PACKAGE_DIR

    def validate(self) -> ManifestValidationResult:
        errors: list[str] = []
        warnings: list[str] = []
        app_pkg = self._root / "appPackage"
        declarative_path = app_pkg / "declarativeAgent.json"
        teams_path = app_pkg / "manifest.json"
        inventory: dict[str, Any] = {
            "package_root": str(self._root),
            "agent_id": "AGENT-SYN-KNOWLEDGE",
            "read_only": True,
            "actions_configured": 0,
        }

        for rel in (
            "appPackage/declarativeAgent.json",
            "appPackage/manifest.json",
            "appPackage/color.png",
            "appPackage/outline.png",
            "instructions/agent-instructions-v1.0.md",
            "knowledge/knowledge-capability.json",
            "conversation_starters.json",
            "package-metadata.json",
        ):
            path = self._root / rel
            inventory[rel] = path.exists()
            if not path.exists():
                errors.append(f"MISSING_PACKAGE_FILE:{rel}")

        referenced_versions: dict[str, str] = {
            "declarative_agent_declared_version": DECLARATIVE_VERSION_EXPECTED,
            "teams_manifest_declared_version": TEAMS_MANIFEST_VERSION_EXPECTED,
        }
        schema_sources: dict[str, str] = {
            "declarative_agent_schema_url": DECLARATIVE_SCHEMA_REF,
            "teams_manifest_schema_url": TEAMS_SCHEMA_REF,
        }

        if declarative_path.exists():
            declarative = json.loads(declarative_path.read_text(encoding="utf-8"))
            if declarative.get("$schema"):
                schema_sources["declarative_agent_schema_url"] = str(declarative["$schema"])
            for field_name in REQUIRED_DECLARATIVE_FIELDS:
                if field_name not in declarative:
                    errors.append(f"DECLARATIVE_MISSING_FIELD:{field_name}")
            referenced_versions["declarative_agent_manifest_version_field"] = str(declarative.get("version", ""))
            if declarative.get("version") != DECLARATIVE_VERSION_EXPECTED:
                warnings.append("DECLARATIVE_VERSION_FIELD_MISMATCH")
            caps = declarative.get("capabilities", [])
            for cap in caps:
                if cap.get("name") not in SUPPORTED_CAPABILITY_TYPES:
                    warnings.append(f"UNSUPPORTED_CAPABILITY:{cap.get('name')}")
            inventory["declarative_agent_name"] = declarative.get("name")
            if declarative.get("actions"):
                errors.append("MUTATING_ACTIONS_NOT_PERMITTED_M11")
            inventory["actions_configured"] = len(declarative.get("actions", []))

        if teams_path.exists():
            teams = json.loads(teams_path.read_text(encoding="utf-8"))
            if teams.get("$schema"):
                schema_sources["teams_manifest_schema_url"] = str(teams["$schema"])
            for field_name in REQUIRED_TEAMS_FIELDS:
                if field_name not in teams:
                    errors.append(f"TEAMS_MANIFEST_MISSING_FIELD:{field_name}")
            referenced_versions["teams_manifest_version_field"] = str(teams.get("manifestVersion", ""))
            if teams.get("manifestVersion") != TEAMS_MANIFEST_VERSION_EXPECTED:
                warnings.append("TEAMS_MANIFEST_VERSION_FIELD_MISMATCH")
            if "copilotAgents" not in teams:
                warnings.append("COPILOT_AGENTS_SECTION_MISSING")
            inventory["teams_app_id"] = teams.get("id")

        structural_ok = len(errors) == 0
        status = "structural-checks-passed" if structural_ok else "reference configuration"
        return ManifestValidationResult(
            structural_validation_passed=structural_ok,
            official_json_schema_validated=False,
            status_label=status,
            errors=errors,
            warnings=warnings,
            inventory=inventory,
            referenced_schema_versions=referenced_versions,
            official_schema_sources=schema_sources,
            remaining_validation_requirements=list(REMAINING_OFFICIAL_VALIDATION),
        )