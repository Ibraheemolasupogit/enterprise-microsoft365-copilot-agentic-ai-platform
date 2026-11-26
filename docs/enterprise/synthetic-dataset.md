# Synthetic Healthcare Enterprise Dataset (M4)

**Status:** implemented · tested
**Milestone:** M4
**Disclaimer:** Fictional data for NOVA Healthcare Services only. Not Microsoft or Salesforce exports.

## Generation

```bash
python3 -m enterprise.generator
python3 -m enterprise.validator
```

- **Seed:** `42` (default, configurable in `enterprise.generator.engine`)
- **Scale profile:** `flagship`
- **Outputs:** `enterprise/output/canonical_dataset.json`, `manifest.json`, `scenario_traceability.json`
- **Adversarial (isolated):** `enterprise/adversarial/invalid_records.json`

## Limitations

- Does not modify M2 assessment scores or imply remediation.
- No real PHI/PII; IDs use `*-SYN-*` patterns.
- Monetary values are illustrative GBP only.
- Agent and CRM records are design-time, not production connectors.

## Related docs

- [Entity relationships](entity-relationships.md)
- [Data dictionary](data-dictionary.md)
- [System of record](system-of-record.md)
- [Scenario traceability](scenario-traceability.md)