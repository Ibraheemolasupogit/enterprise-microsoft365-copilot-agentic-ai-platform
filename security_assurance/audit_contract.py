"""Consistent security audit-event contract and sanitisation."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import uuid
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|secret|token|credential|signing|authorization|bearer|api[_-]?key|private)",
    re.IGNORECASE,
)
PROMPT_CONTENT_KEYS = frozenset({"raw_prompt", "prompt_text", "message_body", "user_message"})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitise_mapping(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not payload:
        return {}
    out: dict[str, Any] = {}
    for key, value in payload.items():
        lower = str(key).lower()
        if key in PROMPT_CONTENT_KEYS:
            out[key] = "[REDACTED_PROMPT]"
            continue
        if SENSITIVE_KEY_PATTERN.search(lower):
            out[key] = "[REDACTED]"
            continue
        if isinstance(value, dict):
            out[key] = sanitise_mapping(value)
        elif isinstance(value, list):
            out[key] = [
                sanitise_mapping(v) if isinstance(v, dict) else ("[REDACTED]" if SENSITIVE_KEY_PATTERN.search(str(v)) else v)
                for v in value
            ]
        else:
            out[key] = value
    return out


def sanitise_error_message(message: str) -> str:
    if not message:
        return ""
    trimmed = message.strip()[:512]
    if SENSITIVE_KEY_PATTERN.search(trimmed) or "Bearer " in trimmed:
        return "Authorisation or credential detail withheld"
    if re.search(r"\b(STAFF|PATIENT|SSN|NHS)[-_]", trimmed, re.IGNORECASE):
        return "Restricted identifier withheld from error surface"
    if re.search(r"\b\d{3}\s?\d{3}\s?\d{4}\b", trimmed):
        return "Restricted identifier withheld from error surface"
    if "nhs number" in trimmed.lower():
        return "Restricted identifier withheld from error surface"
    if re.search(r"£\s?\d{4,}", trimmed):
        return "Restricted financial detail withheld from error surface"
    if re.search(r"\b(SYN-CLINICAL|clinical record|patient mrn)\b", trimmed, re.IGNORECASE):
        return "Restricted clinical detail withheld from error surface"
    return trimmed


@dataclass
class SecurityAuditEvent:
    event_id: str
    correlation_id: str
    timestamp_utc: str
    actor_id: str
    operation: str
    authorization_outcome: str
    resource_reference: str | None = None
    agent_id: str | None = None
    approval_reference: str | None = None
    policy_reference: str | None = None
    failure_classification: str | None = None
    data_classification: str = "internal"
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "correlation_id": self.correlation_id,
            "timestamp_utc": self.timestamp_utc,
            "actor_id": self.actor_id,
            "agent_id": self.agent_id,
            "resource_reference": self.resource_reference,
            "operation": self.operation,
            "authorization_outcome": self.authorization_outcome,
            "approval_reference": self.approval_reference,
            "policy_reference": self.policy_reference,
            "failure_classification": self.failure_classification,
            "data_classification": self.data_classification,
            "detail": sanitise_mapping(self.detail),
        }

    @classmethod
    def create(
        cls,
        *,
        correlation_id: str,
        actor_id: str,
        operation: str,
        authorization_outcome: str,
        **kwargs: Any,
    ) -> "SecurityAuditEvent":
        return cls(
            event_id=f"SEC-AUD-{uuid.uuid4().hex[:12].upper()}",
            correlation_id=correlation_id,
            timestamp_utc=_utc_now_iso(),
            actor_id=actor_id,
            operation=operation,
            authorization_outcome=authorization_outcome,
            **kwargs,
        )


def verify_evidence_integrity_manifest(manifest: dict[str, Any], *, repo_root: str) -> tuple[bool, list[str]]:
    """Verify manifest digest matches current artefact content — not immutable SIEM storage."""
    reasons: list[str] = []
    expected = manifest.get("integrity_sha256")
    artefacts = manifest.get("artefacts")
    if not expected or not isinstance(artefacts, list):
        return False, ["MANIFEST_MALFORMED"]
    actual = integrity_digest([str(x) for x in artefacts], repo_root)
    if not hmac.compare_digest(expected, actual):
        reasons.append("MANIFEST_INTEGRITY_MISMATCH")
    for rel in artefacts:
        if not (Path(repo_root) / str(rel)).is_file():
            reasons.append(f"MANIFEST_ARTEFACT_MISSING:{rel}")
    return len(reasons) == 0, reasons


def integrity_digest(files: list[str], repo_root: str) -> str:
    """Deterministic manifest hash over listed relative paths (content SHA-256)."""
    from pathlib import Path

    root = Path(repo_root)
    parts: list[str] = []
    for rel in sorted(files):
        path = root / rel
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            parts.append(f"{rel}:{digest}")
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()