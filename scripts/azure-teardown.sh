#!/usr/bin/env bash
# Guarded teardown — destructive actions require explicit confirmation (M28).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export NOVA_M27A_HARD_STOP="${NOVA_M27A_HARD_STOP:-1}"
export NOVA_AZURE_LIVE_MUTATIONS="${NOVA_AZURE_LIVE_MUTATIONS:-0}"

DEPLOYMENT_ID="${NOVA_DEPLOYMENT_ID:-}"
RG="${NOVA_TEARDOWN_RESOURCE_GROUP:-}"
DRY_RUN="${NOVA_TEARDOWN_DRY_RUN:-1}"
CONFIRM="${NOVA_TEARDOWN_CONFIRM:-0}"

[[ -n "${DEPLOYMENT_ID}" && -n "${RG}" ]] || { echo "Set NOVA_DEPLOYMENT_ID and NOVA_TEARDOWN_RESOURCE_GROUP" >&2; exit 2; }

[[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED:-0}" == "1" || "${DRY_RUN}" == "1" ]] || {
  echo "BLOCKED: provisioning not authorised" >&2
  exit 3
}

report="$(PYTHONPATH=. python3 - <<'PY'
from azure_deployment.deploy_ops import execute_teardown
import json
import os
inventory = []
raw = os.environ.get("NOVA_TEARDOWN_MOCK_INVENTORY", "")
if raw.strip():
    inventory = json.loads(raw)
out = execute_teardown(
    resource_group=os.environ["NOVA_TEARDOWN_RESOURCE_GROUP"],
    deployment_id=os.environ["NOVA_DEPLOYMENT_ID"],
    subscription_id=os.environ.get("NOVA_EXPECTED_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000"),
    inventory=inventory,
    confirm=os.environ.get("NOVA_TEARDOWN_CONFIRM") == "1",
    dry_run=os.environ.get("NOVA_TEARDOWN_DRY_RUN", "1") == "1",
)
print(json.dumps(out, indent=2, sort_keys=True))
PY
)"
echo "${report}"
echo "${report}" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if not d.get('guard',{}).get('failures') and not d.get('blocked') else 1)" || exit 1

if [[ "${DRY_RUN}" == "1" || "${CONFIRM}" != "1" ]]; then
  echo "Dry-run — deletion plans emitted only"
  exit 0
fi

if [[ "${NOVA_AZURE_LIVE_MUTATIONS}" == "1" && "${NOVA_M27A_HARD_STOP}" != "1" ]]; then
  echo "Live teardown executed via execute_teardown"
  exit 0
fi

echo "Teardown authorised — live mutations disabled (NOVA_AZURE_LIVE_MUTATIONS=0 or NOVA_M27A_HARD_STOP=1)"
exit 0