#!/usr/bin/env bash
# Post-deployment smoke harness — requires live base URL (M27).
set -euo pipefail
BASE="${NOVA_SMOKE_BASE_URL:-}"
if [[ -z "${BASE}" ]]; then
  echo "Set NOVA_SMOKE_BASE_URL to the deployed HTTPS endpoint" >&2
  exit 2
fi
curl -sf "${BASE%/}/healthz"
curl -sf "${BASE%/}/readyz"
code="$(curl -s -o /dev/null -w '%{http_code}' "${BASE%/}/v1/operations/dashboard")"
if [[ "${code}" != "401" && "${code}" != "403" ]]; then
  echo "Expected unauthenticated denial, got ${code}" >&2
  exit 1
fi
echo "Smoke checks passed"