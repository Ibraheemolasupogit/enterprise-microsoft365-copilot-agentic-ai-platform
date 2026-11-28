{
  "contract_id": "NOVA-TELEMETRY-V1",
  "version": "1.0.0",
  "milestone": "M22",
  "synthetic": true,
  "event_categories": {
    "operational_log": "Structured operational logs for tool, workflow and adapter execution",
    "metric": "Aggregated counters, gauges and histogram summaries",
    "trace_span": "Distributed trace span with parent-child linkage",
    "security_audit": "Security and governance audit aligned with M19 contract",
    "business_event": "Durable business outcome or case lifecycle marker"
  },
  "mandatory_fields": [
    "event_id",
    "event_type",
    "event_timestamp_utc",
    "correlation_id",
    "service_name",
    "environment",
    "telemetry_kind"
  ],
  "optional_fields": [
    "observation_timestamp_utc",
    "trace_id",
    "span_id",
    "parent_span_id",
    "component_name",
    "operation_name",
    "scenario_id",
    "actor_reference",
    "agent_reference",
    "resource_reference",
    "operation_outcome",
    "failure_classification",
    "duration_ms",
    "retry_attempt",
    "approval_reference",
    "policy_reference",
    "data_classification",
    "release_version",
    "transport_actual",
    "detail"
  ],
  "sanitisation": {
    "source": "security_assurance.audit_contract.sanitise_mapping",
    "milestone_origin": "M19"
  },
  "opentelemetry_conceptual_mapping": {
    "trace_id": "W3C trace identifier (local UUID when transport does not propagate)",
    "span_id": "Operation boundary within a trace",
    "parent_span_id": "Caller span for hierarchical traces",
    "resource.service.name": "service_name",
    "span.name": "operation_name"
  },
  "native_otlp_export": false,
  "opentelemetry": {
    "opentelemetry_compliance_claimed": false,
    "export_compatibility_verified": false,
    "conceptual_mapping": {
      "trace_id": "W3C trace identifier (local UUID when transport does not propagate)",
      "span_id": "Operation boundary within a trace",
      "parent_span_id": "Caller span for hierarchical traces",
      "resource.service.name": "service_name",
      "span.name": "operation_name"
    },
    "note": "Fields trace_id, span_id and parent_span_id follow OpenTelemetry naming but local emission is not OTLP-export verified."
  }
}
