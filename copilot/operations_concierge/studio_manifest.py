"""Copilot Studio reference configuration structural validation (not import-ready export)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from copilot.paths import REPO_ROOT

STUDIO_ROOT = REPO_ROOT / "copilot" / "studio_package" / "nova-operations-concierge"
OFFICIAL_DOC_URL = "https://learn.microsoft.com/en-us/microsoft-copilot-studio/"


@dataclass
class StudioReferenceValidation:
    structural_validation_passed: bool
    official_schema_validated: bool
    status_label: str
    inventory: dict[str, Any] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    official_schema_sources: list[str] = field(default_factory=list)
    remaining_validation_requirements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "structural_validation_passed": self.structural_validation_passed,
            "official_schema_validated": self.official_schema_validated,
            "status_label": self.status_label,
            "inventory": self.inventory,
            "issues": self.issues,
            "official_schema_sources": self.official_schema_sources,
            "remaining_validation_requirements": self.remaining_validation_requirements,
            "validation_evidence": "local_structural_checks_only",
            "reference_configuration_only": True,
            "import_ready_package_claimed": False,
            "copilot_studio_publication_performed": False,
        }


class CopilotStudioReferenceValidator:
    def validate(self) -> StudioReferenceValidation:
        issues: list[str] = []
        required_files = [
            STUDIO_ROOT / "agent-metadata.json",
            STUDIO_ROOT / "topics.json",
            STUDIO_ROOT / "tools-reference.json",
            STUDIO_ROOT / "conversation_starters.json",
            STUDIO_ROOT / "governance.json",
            STUDIO_ROOT / "authentication-model.json",
            STUDIO_ROOT / "instructions" / "agent-instructions-v1.0.md",
        ]
        for path in required_files:
            if not path.is_file():
                issues.append(f"missing:{path.relative_to(REPO_ROOT)}")

        topics = {}
        tools = {}
        if (STUDIO_ROOT / "topics.json").is_file():
            topics = json.loads((STUDIO_ROOT / "topics.json").read_text(encoding="utf-8"))
        if (STUDIO_ROOT / "tools-reference.json").is_file():
            tools = json.loads((STUDIO_ROOT / "tools-reference.json").read_text(encoding="utf-8"))

        topic_count = len(topics.get("topics", []))
        tool_count = len(tools.get("tools", []))
        if topic_count < 6:
            issues.append("insufficient_topics")
        if tool_count < 8:
            issues.append("insufficient_tools")

        meta_path = STUDIO_ROOT / "agent-metadata.json"
        agent_id = None
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            agent_id = meta.get("agent_id")
            if meta.get("package_type") != "reference_configuration":
                issues.append("package_type_must_be_reference_configuration")

        passed = len(issues) == 0
        return StudioReferenceValidation(
            structural_validation_passed=passed,
            official_schema_validated=False,
            status_label="structural-checks-passed" if passed else "structural-checks-failed",
            inventory={
                "agent_id": agent_id,
                "topics_configured": topic_count,
                "tools_configured": tool_count,
                "generative_orchestration_topics": sum(1 for t in topics.get("topics", []) if t.get("orchestration") == "generative"),
                "deterministic_action_topics": sum(1 for t in topics.get("topics", []) if t.get("orchestration") == "deterministic"),
            },
            issues=issues,
            official_schema_sources=[OFFICIAL_DOC_URL],
            remaining_validation_requirements=[
                "Validate against authorised Copilot Studio environment",
                "Connection reference testing with DLP policies",
                "Solution-aware ALM export/import in non-production",
            ],
        )