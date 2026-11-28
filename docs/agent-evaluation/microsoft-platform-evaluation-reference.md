# Microsoft platform evaluation reference (M20)

**Status:** reference architecture · **Synthetic local evaluation only in this repository**

The M20 local framework (`agent_evaluation/`) provides deterministic evaluation, reliability probes and governance gates. This document maps how that framework **could** align with native Microsoft capabilities — without claiming live execution in NOVA's synthetic programme.

| Local M20 component | Microsoft platform reference | Local execution |
| --- | --- | --- |
| Golden dataset scenarios A–G | Copilot Studio agent evaluation, Foundry evaluation | **Deterministic local only** |
| Knowledge grounding metrics | Groundedness and relevance assessment (Purview / evaluation docs) | M11 local benchmark reused |
| Tool-call evaluation | Agent tool evaluation (Studio / Foundry) | MCP stdio and REST loopback tests |
| Safety cases | Safety evaluation, human evaluation | M19 adversarial + M20 golden security cases |
| Regression gate | Power Platform deployment gates, CI test stages | `agent_evaluation/gate.py` |
| Telemetry / SLOs | Application Insights, service health | Local `performance.py` measurements only |

## Validation notes (2026-11-27)

Capabilities such as Copilot Studio evaluation, Microsoft Foundry evaluation, and Fabric data agent analytics evolve frequently. Validate assumptions against [Microsoft Learn](https://learn.microsoft.com/) before any authorised tenant work.

## Explicit non-claims

- No LLM-as-judge or external model API calls in this repository.
- No Microsoft-hosted evaluation runs or production telemetry ingestion.
- Local timings are **not** production SLA or capacity evidence.