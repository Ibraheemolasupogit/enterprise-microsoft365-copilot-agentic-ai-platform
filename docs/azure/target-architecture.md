# Azure target architecture

**Decision:** adopt_minimal_viable_for_m27_with_reference_documentation

## Minimal viable deployment (M27 candidate)

- Dedicated resource group
- Azure Container Registry (Basic)
- Container Apps environment (consumption)
- Single Container App (min 0, max 1 replica)
- Monolithic Python image: custom app + internal MCP stdio + in-process A2A
- Optional small Azure Files share for SQLite (single writer)

## MCP boundary

internal_subprocess_only

## Comparison matrix

| Dimension | Minimal | Reference |
| --- | --- | --- |
| security | acceptable_for_synthetic_demo | stronger_secret_and_identity_separation |
| operational_complexity | low | moderate |
| cost | fits_£5_one_hour_target | may_exceed_without_tight_teardown |
| reproducibility | high_with_bicep_m26 | high |
| reliability | single_replica | revision_rollback_tested |
| portfolio_value | high | higher_assurance_story |
| teardown_complexity | low | moderate |
