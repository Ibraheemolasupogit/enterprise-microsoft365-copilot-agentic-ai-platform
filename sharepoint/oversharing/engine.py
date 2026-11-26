"""SharePoint oversharing assessment — findings vs remediation execution."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from purview.engine import InformationGovernanceEngine
from purview.paths import CANONICAL_DATASET

OVERLAY_PATH = Path(__file__).resolve().parent.parent / "data" / "permission_overlays.json"


@dataclass
class OversharingFinding:
    finding_id: str
    document_id: str | None
    resource_id: str | None
    category: str
    priority: int
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "document_id": self.document_id,
            "resource_id": self.resource_id,
            "category": self.category,
            "priority": self.priority,
            "reason_codes": self.reason_codes,
        }


@dataclass
class RemediationRecommendation:
    recommendation_id: str
    finding_id: str
    action: str
    authorized_execution: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "finding_id": self.finding_id,
            "action": self.action,
            "authorized_execution": self.authorized_execution,
            "reason": self.reason,
        }


class OversharingAssessmentEngine:
    def __init__(self) -> None:
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._documents = dataset["digital_workplace"]["knowledge_documents"]
        self._overlays = json.loads(OVERLAY_PATH.read_text(encoding="utf-8"))
        self._purview = InformationGovernanceEngine()

    def run_assessment(self) -> dict[str, Any]:
        findings: list[OversharingFinding] = []
        overlay_map = {o["document_id"]: o for o in self._overlays["document_acl_overlays"]}

        for doc in self._documents:
            doc_id = doc["document_id"]
            overlay = overlay_map.get(doc_id, {})
            perms = set(doc.get("permissions", []))
            reasons: list[str] = []
            priority = 3
            category = None

            if overlay.get("anonymous_link"):
                reasons.append("ANONYMOUS_SHARING")
                category = "anonymous_sharing"
                priority = 1
            if overlay.get("everyone_permission") or "everyone_link" in perms:
                reasons.append("EXCESSIVE_PERMISSIONS")
                category = category or "excessive_permissions"
                priority = min(priority, 2)
            if overlay.get("external_guest_access"):
                reasons.append("INAPPROPRIATE_EXTERNAL_ACCESS")
                category = category or "external_access"
                priority = min(priority, 2)
            label = doc.get("sensitivity_label", "internal")
            if label in ("confidential", "highly_confidential") and "everyone_link" in perms:
                reasons.append("SENSITIVE_EXPOSED_TO_BROAD_GROUPS")
                category = category or "sensitive_exposure"
                priority = 1
            if overlay.get("classification_applied") is False:
                reasons.append("MISSING_CLASSIFICATION")
                category = category or "missing_classification"
            if overlay.get("owner_employee_id") is None and doc_id in overlay_map:
                reasons.append("ORPHANED_RESOURCE_OWNERSHIP")
                category = category or "orphaned_ownership"

            if reasons and category:
                findings.append(
                    OversharingFinding(
                        f"OS-FIND-{doc_id}",
                        doc_id,
                        None,
                        category,
                        priority,
                        reasons,
                    )
                )

        findings.sort(key=lambda f: (f.priority, f.finding_id))
        recommendations = self._remediation_register(findings)
        return {
            "synthetic": True,
            "finding_count": len(findings),
            "findings": [f.to_dict() for f in findings],
            "remediation_register": [r.to_dict() for r in recommendations],
            "execution_note": "Remediation recommendations are not auto-executed in simulation",
        }

    def _remediation_register(
        self, findings: list[OversharingFinding]
    ) -> list[RemediationRecommendation]:
        recs: list[RemediationRecommendation] = []
        for finding in findings:
            action = "review_and_restrict_sharing"
            if "ANONYMOUS_SHARING" in finding.reason_codes:
                action = "remove_anonymous_links"
            elif "ORPHANED_RESOURCE_OWNERSHIP" in finding.reason_codes:
                action = "assign_document_owner"
            recs.append(
                RemediationRecommendation(
                    f"OS-REM-{finding.finding_id}",
                    finding.finding_id,
                    action,
                    authorized_execution=False,
                    reason="Human IG approval required before permission mutation",
                )
            )
        return recs