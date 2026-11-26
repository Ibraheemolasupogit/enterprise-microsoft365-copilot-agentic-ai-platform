# Salesforce data contracts (M15)

Contracts live under `salesforce/data/entity_contracts.json` and `salesforce/data/field_mappings.json`.

## Standard objects (Salesforce)

- **Account**, **Contact**, **Case**, **Asset** — partner commercial and service entities.

## Custom objects (proposed programme extensions)

- **External_Service_Request__c** — partner-visible shadow of a Dynamics case.
- **Case_Activity__c** — maintenance timeline and partner messages.

## Dynamics-to-Salesforce mappings

External identifiers, correlation identifiers, case references, partner account identifiers, priority, status, permitted device references, service summaries and synchronisation timestamps are mapped explicitly. Synthetic data only; employee, clinical, procurement and security payloads are **excluded** by deny-by-default outbound allowlists.

## Local simulation

The `salesforce/` package mirrors contracts in SQLite. `live_salesforce_executed` is **false** on all evidence outputs.