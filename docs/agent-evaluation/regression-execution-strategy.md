# M20 regression execution strategy

**Purpose:** Practical repeatability without nested full-suite execution (see M19 `M19RegressionOrderAudit`).

## Layers

| Layer | Command | Purpose |
| --- | --- | --- |
| Fast focused | `PYTHONPATH=. python3 -m unittest tests.test_m20_evaluation tests.test_m20_reliability_verification tests.test_m20_runtime_isolation -q` | M20 metrics, reliability probes, isolation |
| Standard full regression | `PYTHONPATH=. python3 -m unittest discover -s tests -q` | Full programme unittest suite |
| Protocol integration | `PYTHONPATH=. python3 -m unittest tests.test_m16_integration tests.test_m17_a2a_orchestration -q` | MCP, REST and A2A loopback |
| Fault-injection | `PYTHONPATH=. python3 -m agent_evaluation.reliability_harness` (via probes) | Deterministic fault sequences |
| Runtime isolation | `tests/test_m20_runtime_isolation.py` | Concurrent worker overlays |
| Extended order-dependence | `NOVA_M19_ORDER_AUDIT=1 PYTHONPATH=. python3 -m unittest tests.test_m19_targeted_audit.M19RegressionOrderAudit -q` | **Opt-in** — expensive cross-order audit |

## Rules

- Skipped tests must record reasons in evaluation gate output — never hide failures as skips.
- Do not require manual runtime cleanup for standard regression; use isolated `NOVA_*` paths in M20 workers.
- M21 will add broader CI/CD ALM — not implemented in M20.