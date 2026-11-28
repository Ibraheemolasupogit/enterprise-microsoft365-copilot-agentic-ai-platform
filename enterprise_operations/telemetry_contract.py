"""Versioned enterprise telemetry contract — aligns with M19 sanitisation."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from security_assurance.audit_contract import sanitise_mapping

from enterprise_operations.paths import DATA_DIR

TelemetryKind = Literal[
    "operational_log",
    "metric",
    "trace_span",
    "security_audit",
    "business_event",
]

CONTRACT_VERSION = "1.0.0"
MANDATORY_STRING_FIELDS = frozenset(
    {
        "event_id",
        "event_type",
        "event_timestamp_utc",
        "correlation_id",
        "service_name",
        "environment",
    }
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_contract_schema() -> dict[str, Any]:
    path = DATA_DIR / "telemetry_contract_v1.json"
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class EnterpriseTelemetryEvent:
    event_id: str
    event_type: str
    event_timestamp_utc: str
    correlation_id: str
    service_name: str
    environment: str
    telemetry_kind: TelemetryKind
    observation_timestamp_utc: str | None = None
    trace_id: str | None = None
    span_id: str | None = None
    parent_span_id: str | None = None
    component_name: str | None = None
    operation_name: str | None = None
    scenario_id: str | None = None
    actor_reference: str | None = None
    agent_reference: str | None = None
    resource_reference: str | None = None
    operation_outcome: str | None = None
    failure_classification: str | None = None
    duration_ms: float | None = None
    retry_attempt: int | None = None
    approval_reference: str | None = None
    policy_reference: str | None = None
    data_classification: str = "internal"
    release_version: str | None = None
    transport_actual: bool = False
    detail: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        event_type: str,
        correlation_id: str,
        service_name: str,
        telemetry_kind: TelemetryKind,
        environment: str = "local-synthetic",
        **kwargs: Any,
    ) -> "EnterpriseTelemetryEvent":
        return cls(
            event_id=f"EVT-{uuid.uuid4().hex[:12].upper()}",
            event_type=event_type,
            event_timestamp_utc=utc_now(),
            correlation_id=correlation_id,
            service_name=service_name,
            environment=environment,
            telemetry_kind=telemetry_kind,
            **kwargs,
        )

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "contract_version": CONTRACT_VERSION,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "event_timestamp_utc": self.event_timestamp_utc,
            "observation_timestamp_utc": self.observation_timestamp_utc or self.event_timestamp_utc,
            "correlation_id": self.correlation_id,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "service_name": self.service_name,
            "component_name": self.component_name,
            "operation_name": self.operation_name,
            "telemetry_kind": self.telemetry_kind,
            "environment": self.environment,
            "scenario_id": self.scenario_id,
            "actor_reference": self.actor_reference,
            "agent_reference": self.agent_reference,
            "resource_reference": self.resource_reference,
            "operation_outcome": self.operation_outcome,
            "failure_classification": self.failure_classification,
            "duration_ms": self.duration_ms,
            "retry_attempt": self.retry_attempt,
            "approval_reference": self.approval_reference,
            "policy_reference": self.policy_reference,
            "data_classification": self.data_classification,
            "release_version": self.release_version,
            "transport_actual": self.transport_actual,
            "detail": sanitise_mapping(self.detail),
        }
        return {k: v for k, v in payload.items() if v is not None}

    def validate(self) -> tuple[bool, list[str]]:
        errors: list[str] = []
        for key in MANDATORY_STRING_FIELDS:
            value = getattr(self, key.replace("_utc", "").replace("event_timestamp", "event_timestamp_utc"), None)
            if key == "event_timestamp_utc":
                value = self.event_timestamp_utc
            if not value or not str(value).strip():
                errors.append(f"missing_{key}")
        if self.telemetry_kind not in {
            "operational_log",
            "metric",
            "trace_span",
            "security_audit",
            "business_event",
        }:
            errors.append("invalid_telemetry_kind")
        return len(errors) == 0, errors


def validate_event_dict(event: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    for key in MANDATORY_STRING_FIELDS:
        if not event.get(key):
            errors.append(f"missing_{key}")
    kind = event.get("telemetry_kind")
    if kind not in {
        "operational_log",
        "metric",
        "trace_span",
        "security_audit",
        "business_event",
    }:
        errors.append("invalid_telemetry_kind")
    if "detail" in event and isinstance(event["detail"], dict):
        redacted = sanitise_mapping(event["detail"])
        for k, v in redacted.items():
            if str(v) == "[REDACTED]" and "password" in k.lower():
                pass  # expected
        event["detail"] = redacted
    return len(errors) == 0, errors


def opentelemetry_alignment_note() -> dict[str, Any]:
    schema = load_contract_schema()
    return {
        "opentelemetry_compliance_claimed": False,
        "export_compatibility_verified": False,
        "conceptual_mapping": schema.get("opentelemetry_conceptual_mapping", {}),
        "note": (
            "Fields trace_id, span_id and parent_span_id follow OpenTelemetry naming "
            "but local emission is not OTLP-export verified."
        ),
    }


def ingest_tool_audit(record: dict[str, Any], *, scenario_id: str | None = None) -> EnterpriseTelemetryEvent:
    return EnterpriseTelemetryEvent.create(
        event_type="tool_invocation",
        correlation_id=str(record.get("correlation_id") or "CORR-UNKNOWN"),
        service_name="integration.enterprise_operations",
        telemetry_kind="operational_log",
        component_name=record.get("transport"),
        operation_name=record.get("tool_name"),
        operation_outcome=record.get("outcome"),
        duration_ms=record.get("latency_ms"),
        scenario_id=scenario_id,
        transport_actual=record.get("transport") in {"mcp", "rest", "mcp_stdio"},
        detail={"reason_codes": record.get("reason_codes", []), "execution_id": record.get("execution_id")},
    )