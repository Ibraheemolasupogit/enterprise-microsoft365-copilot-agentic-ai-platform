"""Purview information governance engine — distinct control planes."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from purview.paths import CANONICAL_DATASET, DATA_DIR


@dataclass
class GovernanceFinding:
    control_plane: str
    finding_id: str
    severity: str
    document_id: str | None
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "control_plane": self.control_plane,
            "finding_id": self.finding_id,
            "severity": self.severity,
            "document_id": self.document_id,
            "reason_codes": self.reason_codes,
        }


class InformationGovernanceEngine:
    """Classification, labelling, DLP, retention, sharing and audit are evaluated separately."""

    def __init__(self) -> None:
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._documents = dataset["digital_workplace"]["knowledge_documents"]
        self._labels = json.loads((DATA_DIR / "sensitivity_labels.json").read_text(encoding="utf-8"))
        self._sit = json.loads((DATA_DIR / "sensitive_info_types.json").read_text(encoding="utf-8"))
        self._dlp = json.loads((DATA_DIR / "dlp_policies.json").read_text(encoding="utf-8"))
        self._retention = json.loads((DATA_DIR / "retention_policies.json").read_text(encoding="utf-8"))

    def classify_document(self, document_id: str) -> dict[str, Any]:
        doc = self._get_doc(document_id)
        label_key = doc.get("sensitivity_label", "internal")
        label_id = self._labels["label_to_canonical_map"].get(label_key)
        label = next((lbl for lbl in self._labels["labels"] if lbl["label_id"] == label_id), None)
        return {
            "document_id": document_id,
            "classification_applied": bool(label),
            "label_id": label_id,
            "label_metadata": label,
            "note": "Classification metadata does not imply DLP or retention enforcement",
        }

    def evaluate_dlp(self, document_id: str, *, external_share: bool = False) -> dict[str, Any]:
        doc = self._get_doc(document_id)
        cls = self.classify_document(document_id)
        label = cls.get("label_metadata") or {}
        violations: list[str] = []
        for policy in self._dlp["policies"]:
            if not policy.get("enabled"):
                continue
            min_pri = policy.get("conditions", {}).get("minimum_label_priority")
            if min_pri is not None and label.get("priority", 0) >= min_pri and external_share:
                violations.append(policy["policy_id"])
            if policy.get("conditions", {}).get("missing_label") and not cls["classification_applied"]:
                violations.append(policy["policy_id"])
        blocked = any(
            p["action"] == "block"
            for p in self._dlp["policies"]
            if p["policy_id"] in violations
        )
        return {
            "document_id": document_id,
            "external_share": external_share,
            "dlp_violations": violations,
            "enforcement": "block" if blocked else ("audit" if violations else "none"),
            "authorised_for_copilot_grounding": doc.get("authorised_for_copilot_grounding"),
        }

    def evaluate_retention(self, document_id: str) -> dict[str, Any]:
        overlay = next(
            (o for o in self._retention.get("document_retention_overlays", []) if o["document_id"] == document_id),
            None,
        )
        conflicts: list[str] = []
        if overlay and overlay.get("delete_requested"):
            conflicts.append("RETENTION_HOLD_CONFLICT")
        return {
            "document_id": document_id,
            "retention_overlay": overlay,
            "conflicts": conflicts,
        }

    def evaluate_sharing(self, document_id: str, *, guest_access: bool = False) -> dict[str, Any]:
        doc = self._get_doc(document_id)
        cls = self.classify_document(document_id)
        label = cls.get("label_metadata") or {}
        perms = set(doc.get("permissions", []))
        violations: list[str] = []
        if "everyone_link" in perms:
            violations.append("BROAD_PERMISSION")
        if guest_access and not label.get("external_sharing_allowed", False):
            violations.append("EXTERNAL_SHARING_VIOLATION")
        return {
            "document_id": document_id,
            "sharing_violations": violations,
            "access_authorization_separate_from_label": True,
        }

    def audit_event_for_access(self, document_id: str, accessor_employee_id: str) -> dict[str, Any]:
        doc = self._get_doc(document_id)
        return {
            "audit_event_id": f"AUDIT-DOC-{document_id}",
            "document_id": document_id,
            "accessor_employee_id": accessor_employee_id,
            "authorised_for_copilot_grounding": doc.get("authorised_for_copilot_grounding"),
            "synthetic": True,
        }

    def scan_corpus(self) -> dict[str, Any]:
        findings: list[GovernanceFinding] = []
        for doc in self._documents:
            doc_id = doc["document_id"]
            dlp = self.evaluate_dlp(doc_id, external_share="everyone_link" in doc.get("permissions", []))
            if dlp["dlp_violations"]:
                findings.append(
                    GovernanceFinding("dlp", f"FIND-DLP-{doc_id}", "high", doc_id, dlp["dlp_violations"])
                )
            sharing = self.evaluate_sharing(doc_id, guest_access=False)
            if sharing["sharing_violations"]:
                findings.append(
                    GovernanceFinding(
                        "sharing",
                        f"FIND-SHR-{doc_id}",
                        "medium",
                        doc_id,
                        sharing["sharing_violations"],
                    )
                )
            retention = self.evaluate_retention(doc_id)
            if retention["conflicts"]:
                findings.append(
                    GovernanceFinding(
                        "retention",
                        f"FIND-RET-{doc_id}",
                        "high",
                        doc_id,
                        retention["conflicts"],
                    )
                )
        return {
            "synthetic": True,
            "document_count": len(self._documents),
            "dlp_policies": self._dlp["policies"],
            "retention_policies": self._retention["policies"],
            "sensitive_info_types": self._sit["types"],
            "findings": [f.to_dict() for f in findings],
        }

    def _get_doc(self, document_id: str) -> dict[str, Any]:
        doc = next((d for d in self._documents if d["document_id"] == document_id), None)
        if not doc:
            raise KeyError(document_id)
        return doc