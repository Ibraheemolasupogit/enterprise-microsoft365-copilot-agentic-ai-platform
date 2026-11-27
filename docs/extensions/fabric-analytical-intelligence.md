# Fabric analytical intelligence (M18)

**Status:** implemented (allowlisted local queries)
**Milestone:** M18

## Design principles

- Reuse M4 canonical data, M14 Dynamics SQLite, M15 Salesforce SQLite and assessment outputs.
- Distinguish **baseline synthetic**, **simulated local**, **planned production** and **cannot calculate** metrics via semantic contracts.
- Do not provision Fabric capacity, lakehouses or warehouses.

## Artefacts

| Artefact | Path |
| --- | --- |
| Semantic contracts | `extensions/data/semantic_contracts.json` |
| Query catalogue | `extensions/data/query_catalogue.json` |
| Analytical engine | `extensions/fabric/analytical_engine.py` |
| Data agent | `extensions/fabric/data_agent.py` |
| Access policy | `extensions/data/analytical_access.json` |

## Metric honesty

Missing measurements remain missing (for example `METRIC-HR-PAYROLL-VARIANCE` in semantic contracts). The engine returns `missing_data` arrays rather than fabricating values.

## Reference configuration

`extensions/reference/fabric_data_agent.reference.json` (`native_fabric_data_agent_verified: false`).