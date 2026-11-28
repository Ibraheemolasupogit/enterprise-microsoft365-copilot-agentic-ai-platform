{
  "mapping_id": "NOVA-NATIVE-OBS-MAP-V1",
  "native_deployment_verified": false,
  "mappings": [
    {
      "local_source": "integration.observability.audit",
      "native_destination": "Azure Monitor / Application Insights",
      "collection_mechanism": "OpenTelemetry exporter (not verified)",
      "identity_requirements": "Managed identity for ingestion",
      "data_classification": "internal",
      "retention_policy": "Organisation default 90d operational",
      "access_controls": "Platform administrator and SOC",
      "cost_considerations": "Ingestion and retention charges",
      "validation_requirements": "Authorised test tenant with OTLP endpoint"
    },
    {
      "local_source": "security_assurance.audit_contract",
      "native_destination": "Microsoft Purview Audit",
      "collection_mechanism": "Unified audit log API",
      "data_classification": "security_audit",
      "validation_requirements": "Purview subscription and RBAC"
    },
    {
      "local_source": "multi_agent.observability",
      "native_destination": "Copilot Studio analytics",
      "collection_mechanism": "Studio monitoring (reference)",
      "validation_requirements": "Published agent in authorised environment"
    },
    {
      "local_source": "defender scenario evidence",
      "native_destination": "Microsoft Defender XDR",
      "collection_mechanism": "Incident correlation",
      "validation_requirements": "Defender onboarding"
    }
  ]
}
