# Microsoft agent ecosystem reference architecture (M17)

**Status:** reference architecture (not live-verified in this milestone)

## Copilot Studio connected agents

Copilot Studio can orchestrate topics and invoke tools via MCP connectors. In NOVA's programme, Operations Concierge (`AGENT-SYN-OPS`) aligns to the Studio **reference** package under `copilot/studio_package/` — local M17 execution uses the Python coordinator instead of live Studio generative orchestration.

## External A2A specialist agents

Microsoft and partner agents may advertise A2A Agent Cards. NOVA accepts only registry-approved specialists on loopback in M17. Production would require Entra agent identity, Purview labelling and cross-domain security review per ADR-010.

## Microsoft Foundry specialist agents

Foundry-hosted agents are expected to consume MCP tools and expose skills. `native_foundry_a2a_verified: false` — no Foundry deployment in M17.

## Microsoft 365 Copilot entry points

M365 Copilot remains the primary UX for knowledge and workplace scenarios (M10/M11). Multi-agent orchestration supplements service operations; it does not replace M365 Copilot rollout gates (M2 still failed).

## MCP tools consumed by specialists

Endpoint Operations invokes M16 tools (`nova_device_compliance_v1`) via stdio MCP after A2A delegation — evidenced in Scenario F.

## Agent identity and governance

Delegated human identity must constrain effective permissions at each hop. Agent 365 integration patterns are **design-only** until Entra agent identities and lifecycle controls are authorised.

## Human approval boundary

Procurement preparation may indicate `approval_required: true` without agents approving financial transactions. M13 durable approval remains the system of record for mutations.