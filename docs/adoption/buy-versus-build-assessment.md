{
  "schema_version": "1.0",
  "decisions": [
    {
      "topic": "Declarative knowledge agent versus custom RAG",
      "chosen": "Declarative Microsoft 365 agent",
      "rationale": "ADR-006; faster time to value; inherits permissions",
      "evidence": [
        "M11 scenario C"
      ]
    },
    {
      "topic": "Copilot Studio versus custom-engine agent",
      "chosen": "Copilot Studio for Operations Concierge",
      "rationale": "ADR-007; connector governance; human approval",
      "evidence": [
        "M12 scenario B"
      ]
    },
    {
      "topic": "Dynamics 365 and Salesforce interoperability",
      "chosen": "Retain both with integration layer",
      "rationale": "ADR-001/012",
      "evidence": [
        "M15 scenario G"
      ]
    },
    {
      "topic": "Microsoft Fabric versus duplicate analytics platform",
      "chosen": "Fabric Data Agent",
      "rationale": "ADR-007; governed allowlisted analytics",
      "evidence": [
        "M18"
      ]
    }
  ]
}
