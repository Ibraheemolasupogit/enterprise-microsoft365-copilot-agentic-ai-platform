#!/usr/bin/env bash
# Guarded teardown — destructive actions require explicit confirmation (M28).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DEPLOYMENT_ID="${NOVA_DEPLOYMENT_ID:-}"
RG="${NOVA_TEARDOWN_RESOURCE_GROUP:-}"
DRY_RUN="${NOVA_TEARDOWN_DRY_RUN:-1}"
CONFIRM="${NOVA_TEARDOWN_CONFIRM:-0}"
if [[ -z "${DEPLOYMENT_ID}" || -z "${RG}" ]]; then
  echo "Set NOVA_DEPLOYMENT_ID and NOVA_TEARDOWN_RESOURCE_GROUP" >&2
  exit 2
fi
if [[ "${RG}" != rg-nova-m28-* ]]; then
  echo "Resource group pattern guard failed: ${RG}" >&2
  exit 2
fi
PYTHONPATH=. python3 - <<'PY'
from azure_deployment.m26_teardown_guards import evaluate_teardown_guards
import os
out = evaluate_teardown_guards(
    deployment_id=os.environ["NOVA_DEPLOYMENT_ID"],
    subscription_id=os.environ.get("NOVA_EXPECTED_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000"),
    resource_group=os.environ["NOVA_TEARDOWN_RESOURCE_GROUP"],
    confirm_destructive=os.environ.get("NOVA_TEARDOWN_CONFIRM") == "1",
    dry_run=os.environ.get("NOVA_TEARDOWN_DRY_RUN", "1") == "1",
)
import json
print(json.dumps(out, indent=2, sort_keys=True))
raise SystemExit(0 if not out.get("failures") else 1)
PY
if [[ "${DRY_RUN}" == "1" || "${CONFIRM}" != "1" ]]; then
  echo "Dry-run or missing NOVA_TEARDOWN_CONFIRM=1 — no Azure deletions"
  exit 0
fi
echo "M28 live teardown not executed in M26"
exit 3