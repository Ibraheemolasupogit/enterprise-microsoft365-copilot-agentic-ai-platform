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

if python3 -m unittest discover -s tests -q; then
  pass "Assessment unit tests passed"
else
  fail "Assessment unit tests failed"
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
# 8. AGENTS.md milestone discipline markers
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
