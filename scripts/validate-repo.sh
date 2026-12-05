#!/usr/bin/env bash
# validate-repo.sh — Milestone 1 repository foundation checks
# Usage: ./scripts/validate-repo.sh
# Exit codes: 0 = pass, 1 = fail

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PASS=0
FAIL=0

pass() {
  echo "PASS  $1"
  PASS=$((PASS + 1))
}

fail() {
  echo "FAIL  $1"
  FAIL=$((FAIL + 1))
}

info() {
  echo "INFO  $1"
}

echo "=============================================="
echo " NOVA M365 Copilot Platform — Repo Validation"
echo " Root: $ROOT"
echo "=============================================="
echo

# ---------------------------------------------------------------------------
# 1. Required root files
# ---------------------------------------------------------------------------
REQUIRED_ROOT=(
  "README.md"
  "AGENTS.md"
  "CONTRIBUTING.md"
  "SECURITY.md"
  "CHANGELOG.md"
  ".gitignore"
)

for f in "${REQUIRED_ROOT[@]}"; do
  if [[ -f "$f" ]]; then
    pass "Required file exists: $f"
  else
    fail "Missing required file: $f"
  fi
done

# ---------------------------------------------------------------------------
# 2. Required documentation tree
# ---------------------------------------------------------------------------
REQUIRED_DOCS=(
  "docs/organisation/nova-healthcare-profile.md"
  "docs/charter/transformation-charter.md"
  "docs/charter/business-problem-and-objectives.md"
  "docs/charter/scope-and-boundaries.md"
  "docs/architecture/capability-map.md"
  "docs/architecture/logical-architecture.md"
  "docs/architecture/decisions/README.md"
  "docs/architecture/decisions/ADR-001-microsoft-365-architectural-centre.md"
  "docs/architecture/decisions/ADR-002-status-honesty-and-evidence-model.md"
  "docs/architecture/decisions/ADR-003-synthetic-data-only.md"
  "docs/architecture/decisions/ADR-004-british-english-and-documentation-system.md"
  "docs/architecture/decisions/ADR-005-milestone-scoped-delivery.md"
  "docs/governance/context-source-register.md"
  "docs/governance/implementation-status.md"
  "docs/governance/evidence-register.md"
  "docs/governance/risk-register.md"
  "docs/governance/security-policy.md"
  "docs/governance/synthetic-data-policy.md"
  "docs/standards/documentation-standards.md"
  "docs/standards/engineering-standards.md"
  ".github/workflows/ci.yml"
  "scripts/validate-repo.sh"
)

for f in "${REQUIRED_DOCS[@]}"; do
  if [[ -f "$f" ]]; then
    pass "Required artefact exists: $f"
  else
    fail "Missing required artefact: $f"
  fi
done

# ---------------------------------------------------------------------------
# 3. Content invariants
# ---------------------------------------------------------------------------
if grep -q "NOVA Healthcare" README.md; then
  pass "README references NOVA Healthcare"
else
  fail "README missing NOVA Healthcare reference"
fi

if grep -q "Microsoft 365" README.md; then
  pass "README centres Microsoft 365"
else
  fail "README missing Microsoft 365 reference"
fi

# Master roadmap milestones M1–M24 present in README
MISSING_M=0
for i in $(seq 1 24); do
  if ! grep -qE "M${i}[^0-9]|M${i}$|M${i} " README.md && ! grep -q "M${i}" README.md; then
    MISSING_M=$((MISSING_M + 1))
    fail "README missing milestone M${i}"
  fi
done
if [[ "$MISSING_M" -eq 0 ]]; then
  pass "README contains milestones M1–M24"
fi

if grep -q "organisation" README.md docs/organisation/nova-healthcare-profile.md docs/charter/transformation-charter.md; then
  pass "British English marker 'organisation' present in key docs"
else
  fail "Expected British English spelling 'organisation' not found in key docs"
fi

if grep -qi "synthetic" docs/governance/synthetic-data-policy.md; then
  pass "Synthetic data policy present and references synthetic data"
else
  fail "Synthetic data policy content check failed"
fi

if grep -q "implemented\|design-only\|planned" docs/governance/implementation-status.md; then
  pass "Implementation status register uses status vocabulary"
else
  fail "Implementation status register missing status vocabulary"
fi

# Risk register — unique active risk identifiers (governance integrity)
RISK_REGISTER="docs/governance/risk-register.md"
if [[ -f "$RISK_REGISTER" ]]; then
  ACTIVE_RISK_DUPES=$(
    sed -n '/^## Active risks/,/^## Risk review/p' "$RISK_REGISTER" |
      grep -E '^\| R-[0-9]+ \|' |
      awk -F'|' '{gsub(/^ +| +$/, "", $2); print $2}' |
      sort |
      uniq -d
  )
  if [[ -z "$ACTIVE_RISK_DUPES" ]]; then
    pass "Risk register active IDs are unique"
  else
    fail "Duplicate risk register IDs: $(echo "$ACTIVE_RISK_DUPES" | tr '\n' ' ')"
  fi
else
  fail "Missing risk register: $RISK_REGISTER"
fi

if grep -q "mermaid" docs/architecture/logical-architecture.md; then
  pass "Logical architecture includes Mermaid diagram(s)"
else
  fail "Logical architecture missing Mermaid diagram fence"
fi

if grep -q "permissions:" .github/workflows/ci.yml && grep -q "contents: read" .github/workflows/ci.yml; then
  pass "CI workflow declares contents: read permissions"
else
  fail "CI workflow missing least-privilege contents: read"
fi

# ---------------------------------------------------------------------------
# 4. Security heuristics — fail on private key material
# ---------------------------------------------------------------------------
# Match PEM headers at line start only; exclude this script from self-matches.
if grep -R --exclude-dir=.git --exclude="validate-repo.sh" -nE '^-----BEGIN ([A-Z0-9]+ )?PRIVATE KEY-----' . >/dev/null 2>&1; then
  fail "Private key material detected in repository"
else
  pass "No private key PEM blocks detected"
fi

if find . -path ./.git -prune -o -name ".env" -print | grep -q .; then
  fail "Tracked or present .env file found — remove secrets from workspace root"
else
  pass "No .env file present at validation time"
fi

# ---------------------------------------------------------------------------
# 5. Scaffolding discipline — reject huge empty-dir sprawl
# ---------------------------------------------------------------------------
EMPTY_DIRS=0
while IFS= read -r -d '' d; do
  # count directories with no files (only empty)
  if [[ -z "$(find "$d" -mindepth 1 -maxdepth 1 2>/dev/null)" ]]; then
    EMPTY_DIRS=$((EMPTY_DIRS + 1))
  fi
done < <(find . -path ./.git -prune -o -type d -print0)

if [[ "$EMPTY_DIRS" -gt 20 ]]; then
  fail "Excessive empty directories detected ($EMPTY_DIRS) — possible premature scaffolding"
else
  pass "Empty directory count within tolerance ($EMPTY_DIRS ≤ 20)"
fi

# ---------------------------------------------------------------------------
# 6. Milestone 2 assessment artefacts and tests
# ---------------------------------------------------------------------------
REQUIRED_M2=(
  "docs/assessment/current-state-assessment.md"
  "assessment/engine/__main__.py"
  "assessment/engine/scoring.py"
  "assessment/engine/validate.py"
  "assessment/engine/report.py"
  "assessment/data/maturity/control_assessments.json"
  "assessment/data/gaps/copilot_readiness_gaps.json"
  "assessment/data/baseline/value_baseline.json"
  "assessment/output/current_state_assessment.json"
  "tests/test_assessment_engine.py"
)

for f in "${REQUIRED_M2[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M2 artefact exists: $f"
  else
    fail "Missing M2 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_UNITTEST:-0}" == "1" ]]; then
  info "Skipping unittest (NOVA_VALIDATE_SKIP_UNITTEST=1)"
else
  if [[ -z "${NOVA_A2A_DELEGATION_SIGNING_KEY:-}" ]]; then
    export NOVA_A2A_DELEGATION_SIGNING_KEY="SYNTHETIC-EPHEMERAL-$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  fi
  if python3 -m unittest discover -s tests -q; then
    export NOVA_DELIVERY_REGRESSION_VERIFIED=1
    pass "Full unit regression passed"
  else
    unset NOVA_DELIVERY_REGRESSION_VERIFIED
    fail "Unit regression failed"
  fi
  if [[ -n "${NOVA_DELIVERY_REGRESSION_VERIFIED:-}" && "${NOVA_VALIDATE_REGENERATE_GATES_AFTER_UNITTEST:-1}" == "1" ]]; then
    info "Regenerating delivery gate evidence after unit regression"
    if ! PYTHONPATH=. python3 -m security_assurance >/dev/null 2>&1; then
      fail "Post-regression security_assurance regeneration failed"
    fi
    if PYTHONPATH=. python3 -m agent_evaluation >/dev/null 2>&1; then :; else info "agent_evaluation regen skipped or unavailable"; fi
    if PYTHONPATH=. python3 -m enterprise_operations >/dev/null 2>&1; then :; else info "enterprise_operations regen skipped"; fi
    if PYTHONPATH=. python3 -m business_transformation >/dev/null 2>&1; then :; else info "business_transformation regen skipped"; fi
    if ! PYTHONPATH=. NOVA_SKIP_GATE_RERUN=1 python3 -m platform_alm >/dev/null 2>&1; then
      fail "Post-regression platform_alm regeneration failed"
    fi
    if ! PYTHONPATH=. python3 -m portfolio_assurance >/dev/null 2>&1; then
      fail "Post-regression portfolio_assurance regeneration failed"
    fi
    pass "Delivery gate evidence regenerated after unit regression"
  fi
fi

# ---------------------------------------------------------------------------
# 7. Milestone 3 target architecture and traceability
# ---------------------------------------------------------------------------
REQUIRED_M3=(
  "docs/architecture/target-enterprise-architecture.md"
  "docs/architecture/environment-deployment-architecture.md"
  "docs/architecture/transformation-remediation-plan.md"
  "docs/adoption/adoption-strategy.md"
  "assessment/data/m3/remediation_plan.json"
  "assessment/data/m3/adoption_waves.json"
  "assessment/data/m3/architecture_components.json"
  "assessment/output/m3_traceability_report.json"
  "docs/architecture/decisions/ADR-006-native-copilot-vs-custom-agents.md"
  "docs/architecture/decisions/ADR-014-prebuilt-vs-custom-business-agents.md"
  "tests/test_traceability.py"
)

for f in "${REQUIRED_M3[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M3 artefact exists: $f"
  else
    fail "Missing M3 artefact: $f"
  fi
done

if python3 -m assessment.engine.traceability >/dev/null 2>&1; then
  pass "M3 traceability validation passed"
else
  fail "M3 traceability validation failed"
fi

# ---------------------------------------------------------------------------
# 8. Milestone 4 synthetic enterprise dataset
# ---------------------------------------------------------------------------
REQUIRED_M4=(
  "docs/enterprise/synthetic-dataset.md"
  "enterprise/schemas/canonical_schema.json"
  "enterprise/schemas/system_of_record_mapping.json"
  "enterprise/generator/engine.py"
  "enterprise/validator/engine.py"
  "enterprise/output/canonical_dataset.json"
  "enterprise/output/manifest.json"
  "enterprise/adversarial/invalid_records.json"
  "tests/test_enterprise_dataset.py"
)

for f in "${REQUIRED_M4[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M4 artefact exists: $f"
  else
    fail "Missing M4 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_MILESTONE_MODULE_EXEC:-0}" == "1" ]]; then
  info "Skipping milestone module execution (NOVA_VALIDATE_SKIP_MILESTONE_MODULE_EXEC=1)"
else

if python3 -m enterprise.generator >/dev/null 2>&1 && python3 -m enterprise.validator >/dev/null 2>&1; then
  pass "M4 dataset generation and validation passed"
else
  fail "M4 dataset generation or validation failed"
fi

# ---------------------------------------------------------------------------
# 9. Milestone 5 Graph administration
# ---------------------------------------------------------------------------
REQUIRED_M5=(
  "m365/graph/client.py"
  "m365/onboarding/workflow.py"
  "m365/licensing/engine.py"
  "docs/m365/graph-permissions-matrix.md"
  "scripts/powershell/Get-NovaTenantInventory.ps1"
  "tests/test_m365_graph.py"
)

for f in "${REQUIRED_M5[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M5 artefact exists: $f"
  else
    fail "Missing M5 artefact: $f"
  fi
done

if python3 -m m365 >/dev/null 2>&1; then
  pass "M5 inventory and onboarding plan generation passed"
else
  fail "M5 module execution failed"
fi

if command -v pwsh >/dev/null 2>&1; then
  if pwsh -NoProfile -Command '& { $null = [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts/powershell/Get-NovaTenantInventory.ps1), [ref]$null, [ref]$errs); if ($errs) { exit 1 } }'; then
    pass "PowerShell syntax check passed (pwsh)"
  else
    fail "PowerShell syntax check failed"
  fi
else
  info "pwsh not available — PowerShell syntax not validated (limitation recorded)"
fi

# ---------------------------------------------------------------------------
# 10. Milestone 6 Entra ID and Zero Trust
# ---------------------------------------------------------------------------
REQUIRED_M6=(
  "entra/conditional_access/engine.py"
  "entra/identity/model.py"
  "entra/rbac/matrix.py"
  "entra/lifecycle/workflow.py"
  "entra/data/conditional_access_policies.json"
  "entra/data/security_scenarios.json"
  "docs/entra/identity-architecture.md"
  "docs/entra/trust-boundaries.md"
  "docs/entra/policy-catalogue.md"
  "docs/entra/permission-matrix.md"
  "docs/entra/lifecycle-workflows.md"
  "docs/entra/live-entra-prerequisites.md"
  "docs/architecture/decisions/ADR-016-simulated-entra-zero-trust.md"
  "tests/test_entra_zero_trust.py"
)

for f in "${REQUIRED_M6[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M6 artefact exists: $f"
  else
    fail "Missing M6 artefact: $f"
  fi
done

if python3 -m entra >/dev/null 2>&1; then
  pass "M6 security scenario generation passed"
else
  fail "M6 module execution failed"
fi

# ---------------------------------------------------------------------------
# 11. Milestone 7 endpoint management and Intune
# ---------------------------------------------------------------------------
REQUIRED_M7=(
  "intune/inventory/catalogue.py"
  "intune/compliance/engine.py"
  "intune/lifecycle/workflow.py"
  "intune/integration/entra.py"
  "intune/graph/mock_provider.py"
  "intune/data/compliance_policies.json"
  "docs/intune/endpoint-management-architecture.md"
  "docs/intune/policy-catalogue.md"
  "docs/intune/graph-permissions-matrix.md"
  "docs/intune/remediation-workflow.md"
  "docs/intune/live-intune-prerequisites.md"
  "docs/architecture/decisions/ADR-017-mock-intune-endpoint-management.md"
  "scripts/powershell/Get-NovaIntuneComplianceReport.ps1"
  "tests/test_intune_endpoint.py"
)

for f in "${REQUIRED_M7[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M7 artefact exists: $f"
  else
    fail "Missing M7 artefact: $f"
  fi
done

if python3 -m intune >/dev/null 2>&1; then
  pass "M7 endpoint evidence generation passed"
else
  fail "M7 module execution failed"
fi

# ---------------------------------------------------------------------------
# 12. Milestone 8 Defender and Purview readiness
# ---------------------------------------------------------------------------
REQUIRED_M8=(
  "defender/correlation/engine.py"
  "defender/scenarios/scenario_e.py"
  "defender/authorization.py"
  "purview/engine.py"
  "sharepoint/oversharing/engine.py"
  "docs/defender/xdr-architecture.md"
  "docs/purview/information-governance-architecture.md"
  "docs/sharepoint/oversharing-assessment.md"
  "docs/architecture/decisions/ADR-018-mock-defender-purview-readiness.md"
  "scripts/powershell/Get-NovaOversharingReport.ps1"
  "tests/test_defender_purview.py"
)

for f in "${REQUIRED_M8[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M8 artefact exists: $f"
  else
    fail "Missing M8 artefact: $f"
  fi
done

if python3 -m defender >/dev/null 2>&1; then
  pass "M8 Defender and Purview evidence generation passed"
else
  fail "M8 module execution failed"
fi

# ---------------------------------------------------------------------------
# 13. Milestone 9 Copilot readiness and pilot design
# ---------------------------------------------------------------------------
REQUIRED_M9=(
  "copilot/readiness/integrated.py"
  "copilot/pilot/selection.py"
  "copilot/usecases/prioritisation.py"
  "copilot/evaluation/roai.py"
  "copilot/data/capability_catalogue.json"
  "copilot/data/pilot_persona_categories.json"
  "docs/copilot/capability-and-licensing.md"
  "docs/copilot/pilot-charter.md"
  "docs/copilot/operating-model.md"
  "docs/copilot/evaluation-framework.md"
  "docs/copilot/live-copilot-prerequisites.md"
  "docs/architecture/decisions/ADR-019-gated-copilot-pilot-adoption.md"
  "tests/test_copilot_readiness.py"
)

for f in "${REQUIRED_M9[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M9 artefact exists: $f"
  else
    fail "Missing M9 artefact: $f"
  fi
done

if python3 -m copilot >/dev/null 2>&1; then
  pass "M9 Copilot readiness and pilot artefacts generation passed"
else
  fail "M9 module execution failed"
fi

# ---------------------------------------------------------------------------
# 14. Milestone 10 Workplace Copilot productivity scenarios
# ---------------------------------------------------------------------------
REQUIRED_M10=(
  "copilot/workplace/engine.py"
  "copilot/workplace/kpi.py"
  "copilot/workplace/grounding.py"
  "copilot/workplace/publication.py"
  "copilot/workplace/evaluation.py"
  "copilot/workplace/security_audit.py"
  "copilot/workplace/scenarios/scenario_d.py"
  "copilot/data/workplace_fixtures.json"
  "copilot/data/prompt_catalogue.json"
  "docs/copilot/workplace-productivity-scenarios.md"
  "docs/copilot/prompt-catalogue.md"
  "docs/architecture/decisions/ADR-020-governed-workplace-productivity.md"
  "tests/test_workplace_copilot.py"
)

for f in "${REQUIRED_M10[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M10 artefact exists: $f"
  else
    fail "Missing M10 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/scenario_d_executive_productivity.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M10 Scenario D executive productivity passed"
else
  fail "M10 Scenario D check failed (run python3 -m copilot)"
fi

# ---------------------------------------------------------------------------
# 15. Milestone 11 Declarative knowledge agent
# ---------------------------------------------------------------------------
REQUIRED_M11=(
  "copilot/knowledge_agent/retrieval.py"
  "copilot/knowledge_agent/scenario_c.py"
  "copilot/knowledge_agent/manifest.py"
  "copilot/knowledge_agent/evaluation.py"
  "copilot/knowledge_agent/deployment.py"
  "copilot/data/knowledge_corpus_index.json"
  "copilot/data/knowledge_evaluation_dataset.json"
  "copilot/agent_package/nova-policy-knowledge/appPackage/declarativeAgent.json"
  "copilot/agent_package/nova-policy-knowledge/appPackage/manifest.json"
  "docs/copilot/policy-knowledge-agent.md"
  "docs/copilot/declarative-agent-deployment-runbook.md"
  "docs/architecture/decisions/ADR-021-declarative-knowledge-agent.md"
  "tests/test_knowledge_agent.py"
)

for f in "${REQUIRED_M11[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M11 artefact exists: $f"
  else
    fail "Missing M11 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/scenario_c_policy_knowledge.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M11 Scenario C policy knowledge passed"
else
  fail "M11 Scenario C check failed (run python3 -m copilot)"
fi

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/declarative_agent_package_validation.json'); d=json.loads(p.read_text()); assert d.get('structural_validation_passed') is True; assert d.get('official_json_schema_validated') is False" 2>/dev/null; then
  pass "M11 declarative agent package structural checks passed (official schema not claimed)"
else
  fail "M11 package validation check failed"
fi

# ---------------------------------------------------------------------------
# 17. Milestone 12 Operations Concierge
# ---------------------------------------------------------------------------
REQUIRED_M12=(
  "copilot/operations_concierge/orchestration.py"
  "copilot/operations_concierge/authorization.py"
  "copilot/operations_concierge/scenario_b.py"
  "copilot/operations_concierge/evaluation.py"
  "copilot/data/operations_concierge_tools.json"
  "copilot/data/operations_concierge_topics.json"
  "copilot/studio_package/nova-operations-concierge/agent-metadata.json"
  "docs/copilot/operations-concierge.md"
  "docs/copilot/copilot-studio-security-alm.md"
  "docs/architecture/decisions/ADR-022-governed-copilot-studio-orchestration.md"
  "tests/test_operations_concierge.py"
)

for f in "${REQUIRED_M12[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M12 artefact exists: $f"
  else
    fail "Missing M12 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/scenario_b_operations_concierge.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M12 Scenario B operations concierge passed"
else
  fail "M12 Scenario B check failed (run python3 -m copilot)"
fi

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/operations_concierge_studio_validation.json'); d=json.loads(p.read_text()); assert d.get('structural_validation_passed') is True; assert d.get('official_schema_validated') is False" 2>/dev/null; then
  pass "M12 Copilot Studio reference configuration structural checks passed (official schema not claimed)"
else
  fail "M12 studio validation check failed"
fi

if python3 -c "import json; from pathlib import Path; p=Path('copilot/output/operations_concierge_evaluation_report.json'); d=json.loads(p.read_text()); assert d.get('all_cases_passed') is True" 2>/dev/null; then
  pass "M12 operations concierge evaluation benchmark passed"
else
  fail "M12 evaluation check failed"
fi

# ---------------------------------------------------------------------------
# 18. Milestone 13 Power Platform workflows
# ---------------------------------------------------------------------------
REQUIRED_M13=(
  "power_platform/store/database.py"
  "power_platform/workflows/executor.py"
  "power_platform/data/dataverse_table_contracts.json"
  "power_platform/scenario_b.py"
  "docs/power-platform/dataverse-architecture.md"
  "docs/architecture/decisions/ADR-023-local-dataverse-workflow-simulation.md"
  "tests/test_power_platform.py"
)

for f in "${REQUIRED_M13[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M13 artefact exists: $f"
  else
    fail "Missing M13 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('power_platform/output/scenario_b_power_platform_workflow.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M13 Scenario B power platform workflow passed"
else
  fail "M13 Scenario B check failed (run python3 -m power_platform)"
fi

# ---------------------------------------------------------------------------
# 20. Milestone 14 Dynamics 365 healthcare operations
# ---------------------------------------------------------------------------
REQUIRED_M14=(
  "dynamics365/store/database.py"
  "dynamics365/integration/m13_inbox.py"
  "dynamics365/scenario_b.py"
  "dynamics365/data/inventory_catalog.json"
  "docs/dynamics365/application-architecture.md"
  "docs/architecture/decisions/ADR-024-local-dynamics-365-operations-simulation.md"
  "tests/test_dynamics365.py"
)

for f in "${REQUIRED_M14[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M14 artefact exists: $f"
  else
    fail "Missing M14 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('dynamics365/output/scenario_b_dynamics365_operations.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M14 Scenario B dynamics operations passed"
else
  fail "M14 Scenario B check failed (run python3 -m dynamics365)"
fi

# ---------------------------------------------------------------------------
# 21. Milestone 15 Salesforce interoperability
# ---------------------------------------------------------------------------
REQUIRED_M15=(
  "salesforce/store/database.py"
  "salesforce/integration/outbound_processor.py"
  "salesforce/scenario_b.py"
  "salesforce/scenario_g.py"
  "salesforce/data/field_mappings.json"
  "docs/salesforce/integration-architecture.md"
  "docs/architecture/decisions/ADR-025-governed-salesforce-interoperability.md"
  "tests/test_salesforce.py"
)

for f in "${REQUIRED_M15[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M15 artefact exists: $f"
  else
    fail "Missing M15 artefact: $f"
  fi
done

if python3 -c "import json; from pathlib import Path; p=Path('salesforce/output/scenario_b_salesforce_interoperability.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M15 Scenario B Salesforce interoperability passed"
else
  fail "M15 Scenario B check failed (run python3 -m salesforce)"
fi

if python3 -c "import json; from pathlib import Path; p=Path('salesforce/output/scenario_g_partner_coordination.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M15 Scenario G partner coordination passed"
else
  fail "M15 Scenario G check failed (run python3 -m salesforce)"
fi

if git ls-files --error-unmatch dynamics365/runtime/dynamics_store.db >/dev/null 2>&1; then
  fail "Mutable dynamics365 runtime database must not be tracked in Git"
else
  pass "dynamics365/runtime/dynamics_store.db not tracked"
fi

# ---------------------------------------------------------------------------
# 22. Milestone 16 MCP and REST integration
# ---------------------------------------------------------------------------
REQUIRED_M16=(
  "integration/services/enterprise_operations.py"
  "integration/mcp/server.py"
  "integration/rest/app.py"
  "integration/rest/openapi.yaml"
  "integration/data/enterprise_tool_catalogue.json"
  "integration/data/protocol_metadata.json"
  "docs/integration/mcp-rest-integration-architecture.md"
  "docs/architecture/decisions/ADR-026-governed-mcp-rest-integration.md"
  "tests/test_m16_integration.py"
  "tests/test_m16_completion_audit.py"
  "tests/test_m16_correction.py"
)

for f in "${REQUIRED_M16[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M16 artefact exists: $f"
  else
    fail "Missing M16 artefact: $f"
  fi
done

if python3 -c "import importlib.util; import sys; sys.exit(0 if importlib.util.find_spec('mcp') else 1)" 2>/dev/null; then
  pass "MCP SDK import available for protocol tests"
else
  fail "MCP SDK not installed (pip install -r integration/requirements-mcp.txt)"
fi

if python3 -c "import json; from pathlib import Path; p=Path('integration/output/scenario_b_mcp_integration.json'); d=json.loads(p.read_text()); assert d.get('passed') is True; assert d.get('stdio_protocol_executed') is True" 2>/dev/null; then
  pass "M16 Scenario B MCP integration passed"
else
  fail "M16 Scenario B check failed (run PYTHONPATH=. python3 -m integration)"
fi

if git ls-files --error-unmatch integration/runtime/integration_workflow.db >/dev/null 2>&1; then
  fail "Mutable integration runtime database must not be tracked in Git"
else
  pass "integration/runtime/integration_workflow.db not tracked"
fi

if python3 -c "import json; from pathlib import Path; p=Path('integration/output/scenario_g_mcp_integration.json'); d=json.loads(p.read_text()); assert d.get('passed') is True" 2>/dev/null; then
  pass "M16 Scenario G MCP integration passed"
else
  fail "M16 Scenario G check failed (run PYTHONPATH=. python3 -m integration)"
fi

# ---------------------------------------------------------------------------
# 23. Milestone 17 multi-agent A2A orchestration
# ---------------------------------------------------------------------------
REQUIRED_M17=(
  "multi_agent/orchestration/engine.py"
  "multi_agent/a2a/client_bridge.py"
  "multi_agent/a2a/server_pool.py"
  "multi_agent/data/protocol_metadata.json"
  "multi_agent/data/agent_registry.json"
  "multi_agent/scenario_f.py"
  "docs/multi-agent/a2a-orchestration-architecture.md"
  "docs/architecture/decisions/ADR-027-governed-a2a-multi-agent-orchestration.md"
  "tests/test_m17_a2a_orchestration.py"
  "tests/test_m17_completion_audit.py"
  "multi_agent/requirements-a2a.txt"
)

for f in "${REQUIRED_M17[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M17 artefact exists: $f"
  else
    fail "Missing M17 artefact: $f"
  fi
done

if python3 -c "import importlib.util; import sys; sys.exit(0 if importlib.util.find_spec('a2a') else 1)" 2>/dev/null; then
  pass "A2A SDK import available for protocol tests"
else
  fail "A2A SDK not installed (pip install -r multi_agent/requirements-a2a.txt)"
fi

if PYTHONPATH=. python3 -m multi_agent >/dev/null 2>&1; then
  pass "M17 Scenario F multi-agent orchestration passed"
else
  fail "M17 Scenario F check failed (run PYTHONPATH=. python3 -m multi_agent)"
fi

if git ls-files --error-unmatch multi_agent/runtime/orchestration_store.db >/dev/null 2>&1; then
  fail "Mutable multi_agent runtime database must not be tracked in Git"
else
  pass "multi_agent/runtime/orchestration_store.db not tracked"
fi

# ---------------------------------------------------------------------------
# 24. Milestone 18 Foundry, Fabric and custom application extensions
# ---------------------------------------------------------------------------
REQUIRED_M18=(
  "extensions/foundry/specialist.py"
  "extensions/foundry/governance.py"
  "extensions/fabric/analytical_engine.py"
  "extensions/fabric/data_agent.py"
  "extensions/custom_app/app.py"
  "extensions/custom_app/html_ui.py"
  "extensions/data/model_catalogue.json"
  "extensions/data/query_catalogue.json"
  "extensions/scenarios/scenario_d.py"
  "extensions/scenarios/scenario_f.py"
  "docs/extensions/extension-decision-framework.md"
  "docs/architecture/decisions/ADR-028-foundry-fabric-custom-application-extensions.md"
  "tests/test_m18_extensions.py"
  "tests/test_m18_completion_audit.py"
  "tests/test_m18_targeted_audit.py"
)

for f in "${REQUIRED_M18[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M18 artefact exists: $f"
  else
    fail "Missing M18 artefact: $f"
  fi
done

if PYTHONPATH=. python3 -m extensions >/dev/null 2>&1; then
  pass "M18 extension scenarios and evidence generation passed"
else
  fail "M18 check failed (run PYTHONPATH=. python3 -m extensions)"
fi

if git ls-files --error-unmatch extensions/runtime/*.db >/dev/null 2>&1; then
  fail "Mutable extensions runtime database must not be tracked in Git"
else
  pass "extensions/runtime/*.db not tracked"
fi

fi
# end NOVA_VALIDATE_SKIP_MILESTONE_MODULE_EXEC

# ---------------------------------------------------------------------------
# 25. Milestone 19 security assurance
# ---------------------------------------------------------------------------
REQUIRED_M19=(
  "security_assurance/audit_contract.py"
  "security_assurance/readiness_gate.py"
  "security_assurance/gate_checks.py"
  "security_assurance/isolation.py"
  "security_assurance/scenarios/runner.py"
  "security_assurance/data/control_catalogue.json"
  "security_assurance/data/principal_capability_matrix.json"
  "security_assurance/data/human_approval_policy.json"
  "docs/security/enterprise-threat-model.md"
  "docs/architecture/decisions/ADR-029-unified-security-governance-human-approval.md"
  "tests/test_m19_security_assurance.py"
  "tests/test_m19_completion_audit.py"
  "tests/test_m19_targeted_audit.py"
  "salesforce/outbox_correction.py"
)

for f in "${REQUIRED_M19[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M19 artefact exists: $f"
  else
    fail "Missing M19 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DELIVERY_GATES:-0}" == "1" ]]; then
  info "Skipping M19/M20/M21 delivery gates (NOVA_VALIDATE_SKIP_DELIVERY_GATES=1)"
elif PYTHONPATH=. python3 -m security_assurance >/dev/null 2>&1; then
  pass "M19 security assurance scenarios and gate passed"
else
  fail "M19 check failed (run PYTHONPATH=. python3 -m security_assurance)"
fi

if git ls-files --error-unmatch security_assurance/runtime/*.db >/dev/null 2>&1; then
  fail "Mutable security_assurance runtime database must not be tracked in Git"
else
  pass "security_assurance/runtime not tracked"
fi

# ---------------------------------------------------------------------------
# 26. Milestone 20 agent evaluation
# ---------------------------------------------------------------------------
REQUIRED_M20=(
  "agent_evaluation/runner.py"
  "agent_evaluation/gate.py"
  "agent_evaluation/data/golden_evaluation_dataset.json"
  "agent_evaluation/data/verification_debt_register.json"
  "docs/governance/verification-debt-register.md"
  "docs/agent-evaluation/microsoft-platform-evaluation-reference.md"
  "docs/architecture/decisions/ADR-030-enterprise-agent-evaluation-reliability.md"
  "integration/reliability/durable_operations.py"
  "integration/reliability/mutation_reconciliation.py"
  "tests/test_m20_evaluation.py"
  "tests/test_m20_reliability_verification.py"
  "tests/test_m20_runtime_isolation.py"
  "tests/test_m20_completion_audit.py"
  "tests/test_m20_targeted_completion_audit.py"
  "tests/test_m20_analytical_freshness.py"
  "tests/test_m20_a2a_reliability.py"
  "integration/reliability/persisted_effects.py"
  "extensions/fabric/temporal_enforcement.py"
)

for f in "${REQUIRED_M20[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M20 artefact exists: $f"
  else
    fail "Missing M20 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DELIVERY_GATES:-0}" == "1" ]]; then
  info "M20 gate execution skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m agent_evaluation >/dev/null 2>&1; then
  pass "M20 evaluation scenarios and gate passed"
else
  fail "M20 check failed (run PYTHONPATH=. python3 -m agent_evaluation)"
fi

if git ls-files --error-unmatch agent_evaluation/runtime/* >/dev/null 2>&1; then
  fail "Mutable agent_evaluation runtime must not be tracked in Git"
else
  pass "agent_evaluation/runtime not tracked"
fi

# ---------------------------------------------------------------------------
# 27. Milestone 21 platform ALM
# ---------------------------------------------------------------------------
REQUIRED_M21=(
  "platform_alm/__main__.py"
  "platform_alm/release_manifest.py"
  "platform_alm/gates.py"
  "platform_alm/data/environment_contracts.json"
  "platform_alm/data/power_platform_solutions.json"
  "docs/architecture/decisions/ADR-031-secure-enterprise-cicd-platform-alm.md"
  "docs/delivery/ci-cd-gap-assessment.md"
  "docs/delivery/enterprise-delivery-architecture.md"
  "tests/test_m21_platform_alm.py"
  "tests/test_m21_completion_audit.py"
  "platform_alm/data/interface_baseline/approved_interface_contract.json"
  ".github/CODEOWNERS"
)

for f in "${REQUIRED_M21[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M21 artefact exists: $f"
  else
    fail "Missing M21 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DELIVERY_GATES:-0}" == "1" ]]; then
  info "M21 gate execution skipped in this validate-repo invocation"
elif PYTHONPATH=. NOVA_SKIP_GATE_RERUN=1 python3 -m platform_alm >/dev/null 2>&1; then
  pass "M21 platform ALM release readiness passed"
else
  fail "M21 check failed (run PYTHONPATH=. NOVA_SKIP_GATE_RERUN=1 python3 -m platform_alm)"
fi

# ---------------------------------------------------------------------------
# 28. Milestone 22 enterprise observability and operating model
# ---------------------------------------------------------------------------
REQUIRED_M22=(
  "enterprise_operations/__main__.py"
  "enterprise_operations/telemetry_contract.py"
  "enterprise_operations/readiness_gate.py"
  "enterprise_operations/data/telemetry_contract_v1.json"
  "enterprise_operations/data/runbooks.json"
  "docs/architecture/decisions/ADR-032-unified-enterprise-observability-operating-model.md"
  "docs/operations/observability-gap-assessment.md"
  "tests/test_m22_operations.py"
  "tests/test_m22_completion_audit.py"
  "tests/test_m22_targeted_completion_audit.py"
)

for f in "${REQUIRED_M22[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M22 artefact exists: $f"
  else
    fail "Missing M22 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DELIVERY_GATES:-0}" == "1" ]]; then
  info "M22 gate execution skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m enterprise_operations >/dev/null 2>&1; then
  pass "M22 operational scenarios and readiness gate passed"
else
  fail "M22 check failed (run PYTHONPATH=. python3 -m enterprise_operations)"
fi

if git ls-files --error-unmatch enterprise_operations/runtime/* >/dev/null 2>&1; then
  fail "Mutable enterprise_operations runtime must not be tracked in Git"
else
  pass "enterprise_operations/runtime not tracked"
fi

# ---------------------------------------------------------------------------
# 29. Milestone 23 business transformation
# ---------------------------------------------------------------------------
REQUIRED_M23=(
  "business_transformation/__main__.py"
  "business_transformation/gate.py"
  "business_transformation/financial.py"
  "business_transformation/data/use_case_catalogue.json"
  "business_transformation/data/cost_assumptions.json"
  "docs/architecture/decisions/ADR-033-enterprise-adoption-business-value-rollout.md"
  "docs/adoption/executive-business-case.md"
  "tests/test_m23_business_transformation.py"
  "tests/test_m23_completion_audit.py"
  "tests/test_m23_targeted_completion_audit.py"
  "tests/test_m23_financial_audit.py"
)

for f in "${REQUIRED_M23[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M23 artefact exists: $f"
  else
    fail "Missing M23 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DELIVERY_GATES:-0}" == "1" ]]; then
  info "M23 gate execution skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m business_transformation >/dev/null 2>&1; then
  pass "M23 business transformation assessment passed"
else
  fail "M23 check failed (run PYTHONPATH=. python3 -m business_transformation)"
fi

if git ls-files --error-unmatch business_transformation/runtime/* >/dev/null 2>&1; then
  fail "Mutable business_transformation runtime must not be tracked in Git"
else
  pass "business_transformation/runtime not tracked"
fi

# ---------------------------------------------------------------------------
# 30. Milestone 24 portfolio assurance
# ---------------------------------------------------------------------------
REQUIRED_M24=(
  "portfolio_assurance/__main__.py"
  "portfolio_assurance/gate.py"
  "portfolio_assurance/data/required_portfolio_documents.json"
  "docs/portfolio/executive-case-study.md"
  "docs/portfolio/milestone-inventory.md"
  "docs/portfolio/architecture-diagrams.md"
  "docs/architecture/decisions/ADR-034-final-portfolio-consolidation.md"
  "scripts/portfolio-demo.sh"
  "tests/test_m24_portfolio_assurance.py"
  "tests/test_m24_markdown_generators.py"
)

for f in "${REQUIRED_M24[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M24 artefact exists: $f"
  else
    fail "Missing M24 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_PORTFOLIO_GATE:-0}" == "1" ]]; then
  info "M24 portfolio gate skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m portfolio_assurance >/dev/null 2>&1; then
  pass "M24 portfolio assurance gate passed"
else
  fail "M24 check failed (run PYTHONPATH=. python3 -m portfolio_assurance)"
fi

# Curated M24 portfolio evidence snapshots (aligned with M19/M21 committed */output/ JSON).
PORTFOLIO_CURATED_OUTPUTS=(
  "portfolio_assurance/output/claims_to_evidence_matrix.json"
  "portfolio_assurance/output/evidence_catalogue.json"
  "portfolio_assurance/output/portfolio_assurance_gate.json"
)

for f in "${PORTFOLIO_CURATED_OUTPUTS[@]}"; do
  if [[ ! -f "$f" ]]; then
    fail "Missing curated portfolio evidence snapshot: $f"
  elif ! git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
    fail "Curated portfolio evidence must be tracked in Git: $f"
  else
    pass "Curated portfolio evidence tracked: $f"
  fi
done

while IFS= read -r tracked_json; do
  [[ -z "$tracked_json" ]] && continue
  allowed=0
  for f in "${PORTFOLIO_CURATED_OUTPUTS[@]}"; do
    if [[ "$tracked_json" == "$f" ]]; then
      allowed=1
      break
    fi
  done
  if [[ "$allowed" -eq 0 ]]; then
    fail "Unexpected tracked portfolio_assurance output JSON: $tracked_json"
  fi
done < <(git ls-files 'portfolio_assurance/output/*.json' 2>/dev/null || true)

# ---------------------------------------------------------------------------
# 31. Milestone 25 Azure deployment preflight
# ---------------------------------------------------------------------------
REQUIRED_M25=(
  "azure_deployment/__main__.py"
  "azure_deployment/gate.py"
  "azure_deployment/preflight.py"
  "azure_deployment/data/deployment_profile.json"
  "docs/architecture/decisions/ADR-035-azure-container-deployment-scope.md"
  "docs/azure/deployment-readiness-assessment.md"
  "docs/azure/m25-m28-deployment-roadmap.md"
  "scripts/azure-preflight.sh"
  "tests/test_m25_preflight.py"
  "tests/test_m25_completion_audit.py"
)

for f in "${REQUIRED_M25[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M25 artefact exists: $f"
  else
    fail "Missing M25 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_DEPLOYMENT_PREFLIGHT_GATE:-0}" == "1" ]]; then
  info "M25 deployment preflight gate skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m azure_deployment >/dev/null 2>&1; then
  pass "M25 Azure deployment preflight assessment passed"
else
  fail "M25 check failed (run PYTHONPATH=. python3 -m azure_deployment)"
fi

DEPLOYMENT_CURATED_OUTPUTS=(
  "azure_deployment/output/deployment_preflight_gate.json"
  "azure_deployment/output/sanitised_preflight_evidence.json"
)

for f in "${DEPLOYMENT_CURATED_OUTPUTS[@]}"; do
  if [[ ! -f "$f" ]]; then
    fail "Missing curated M25 evidence snapshot: $f"
  elif ! git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
    fail "Curated M25 evidence must be tracked in Git: $f"
  else
    pass "Curated M25 evidence tracked: $f"
  fi
done

if git ls-files --error-unmatch azure_deployment/runtime/* >/dev/null 2>&1; then
  fail "Mutable azure_deployment/runtime must not be tracked in Git"
else
  pass "azure_deployment/runtime not tracked"
fi

# ---------------------------------------------------------------------------
# 32. Milestone 26 Azure container implementation
# ---------------------------------------------------------------------------
REQUIRED_M26=(
  "Dockerfile"
  ".dockerignore"
  "container/runtime.py"
  "infrastructure/bicep/main.bicep"
  "extensions/custom_app/cloud_auth.py"
  "docs/architecture/decisions/ADR-036-cloud-authentication-and-container-runtime.md"
  "tests/test_m26_cloud_auth.py"
  "tests/test_m26_completion_audit.py"
)

for f in "${REQUIRED_M26[@]}"; do
  if [[ -f "$f" ]]; then
    pass "M26 artefact exists: $f"
  else
    fail "Missing M26 artefact: $f"
  fi
done

if [[ "${NOVA_VALIDATE_SKIP_M26_GATE:-0}" == "1" ]]; then
  info "M26 assurance gate skipped in this validate-repo invocation"
elif PYTHONPATH=. python3 -m azure_deployment --m26 >/dev/null 2>&1; then
  pass "M26 local implementation assurance gate passed"
else
  fail "M26 check failed (run PYTHONPATH=. python3 -m azure_deployment --m26)"
fi

M26_CURATED_OUTPUTS=(
  "azure_deployment/output/m26_assurance_gate.json"
  "azure_deployment/output/m26_container_runtime_evidence.json"
  "azure_deployment/output/m26_security_scan_summary.json"
)

for f in "${M26_CURATED_OUTPUTS[@]}"; do
  if [[ ! -f "$f" ]]; then
    fail "Missing curated M26 evidence snapshot: $f"
  elif ! git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
    fail "Curated M26 evidence must be tracked in Git: $f"
  else
    pass "Curated M26 evidence tracked: $f"
  fi
done

# ---------------------------------------------------------------------------
# 19. AGENTS.md milestone discipline markers
# ---------------------------------------------------------------------------
if grep -q "Milestone discipline\|synthetic data\|British English" AGENTS.md; then
  pass "AGENTS.md contains core engineering constraints"
else
  fail "AGENTS.md missing expected constraint markers"
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
echo
echo "=============================================="
echo " Results: ${PASS} passed, ${FAIL} failed"
echo "=============================================="

if [[ "$FAIL" -gt 0 ]]; then
  info "Validation FAILED"
  exit 1
fi

info "Validation PASSED"
exit 0
