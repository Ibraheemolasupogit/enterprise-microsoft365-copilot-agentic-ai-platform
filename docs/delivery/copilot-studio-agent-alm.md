# Copilot Studio agent lifecycle (reference)

Operations Concierge and supporting agents (M12) follow:

1. Version-controlled instructions, topics, actions and knowledge references in repository source.
2. Environment-specific connection references and secrets outside Git (`platform_alm/data/environment_contracts.json` patterns).
3. MCP tool definitions and A2A delegation references pinned to interface versions.
4. Evaluation datasets (M20) required before promotion past Test.
5. Publication vs solution transport: publication updates agent runtime; solutions move components — both require approval matrix sign-off.
6. Rollback: instruction rollback via Git tag; native studio rollback requires authorised tenant operations.

The local Operations Concierge remains **deterministic simulation**, not a native deployed Copilot Studio agent.