#!/usr/bin/env bash
# Governed Azure deployment — mutations require NOVA_CLOUD_PROVISIONING_AUTHORISED=1 and NOVA_AZURE_LIVE_MUTATIONS=1.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

MODE="${NOVA_DEPLOY_MODE:-preview}"
export NOVA_M27A_HARD_STOP="${NOVA_M27A_HARD_STOP:-1}"
export NOVA_AZURE_LIVE_MUTATIONS="${NOVA_AZURE_LIVE_MUTATIONS:-0}"
export NOVA_CLOUD_PROVISIONING_AUTHORISED="${NOVA_CLOUD_PROVISIONING_AUTHORISED:-0}"

STAGE1="${ROOT}/infrastructure/bicep/stage1-foundation.bicep"
STAGE2="${ROOT}/infrastructure/bicep/stage2-application.bicep"

capture_deploy_ops() {
  local mode="$1"
  local tmp
  tmp="$(mktemp)"
  set +e
  PYTHONPATH=. python3 -m azure_deployment.deploy_ops --mode "${mode}" >"${tmp}" 2>&1
  local ec=$?
  set -e
  cat "${tmp}"
  report="$(cat "${tmp}")"
  rm -f "${tmp}"
  return "${ec}"
}

run_guards_json() {
  PYTHONPATH=. python3 - <<'PY'
from azure_deployment.deploy_guards import evaluate_deploy_guards
import json
import os
print(json.dumps(evaluate_deploy_guards(
    mode=os.environ.get("NOVA_DEPLOY_MODE", "preview"),
    subscription_id=os.environ.get("NOVA_EXPECTED_SUBSCRIPTION_ID", "00000000-0000-0000-0000-000000000000"),
    region=os.environ.get("NOVA_DEPLOY_REGION", "uksouth"),
    environment_name=os.environ.get("NOVA_DEPLOY_ENV", "m27-demo"),
    deployment_id=os.environ.get("NOVA_DEPLOYMENT_ID", "DEPLOY-UNSET"),
    provisioning_authorised=os.environ.get("NOVA_CLOUD_PROVISIONING_AUTHORISED") == "1",
), indent=2, sort_keys=True))
PY
}

guard_json="$(run_guards_json)"
echo "${guard_json}"
failures="$(echo "${guard_json}" | python3 -c "import json,sys; d=json.load(sys.stdin); print('|'.join(d.get('failures') or []))")"

if [[ -n "${failures}" && "${MODE}" != "preview" ]]; then
  echo "BLOCKED: ${failures}" >&2
  exit 3
fi

case "${MODE}" in
  preview)
    if [[ -n "${failures}" ]]; then
      echo "Preview guard note: ${failures}" >&2
    fi
    if command -v az >/dev/null 2>&1 && [[ -n "${NOVA_EXPECTED_SUBSCRIPTION_ID:-}" && -n "${NOVA_DEPLOYMENT_ID:-}" ]]; then
      az account set --subscription "${NOVA_EXPECTED_SUBSCRIPTION_ID}"
      az deployment sub what-if \
        --location "${NOVA_DEPLOY_REGION:-uksouth}" \
        --template-file "${STAGE1}" \
        --parameters \
        environmentName="${NOVA_DEPLOY_ENV:-m27-demo}" \
        location="${NOVA_DEPLOY_REGION:-uksouth}" \
        deploymentId="${NOVA_DEPLOYMENT_ID}" \
        expectedSubscriptionId="${NOVA_EXPECTED_SUBSCRIPTION_ID}"
    else
      echo "Preview: stage1 plan emitted via deploy_ops (no live what-if)"
      set +e
      capture_deploy_ops foundation >/dev/null
      set -e
    fi
    exit 0
    ;;

  foundation)
    [[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED}" == "1" ]] || { echo "BLOCKED: not authorised" >&2; exit 3; }
    set +e
    capture_deploy_ops foundation
    ops_ec=$?
    set -e
    if [[ "${ops_ec}" -eq 0 ]]; then
      if echo "${report}" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if not d.get('blocked') else 3)"; then
        if [[ "${NOVA_AZURE_LIVE_MUTATIONS}" == "1" && "${NOVA_M27A_HARD_STOP}" != "1" ]]; then
          echo "Live stage 1 executed"
        else
          echo "Stage 1 command plan validated — live mutations disabled (NOVA_AZURE_LIVE_MUTATIONS=0 or NOVA_M27A_HARD_STOP=1)"
        fi
        exit 0
      fi
    fi
    exit 3
    ;;

  publish-image)
    [[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED}" == "1" ]] || exit 3
    export NOVA_DEPLOY_MODE=publish-image
    set +e
    capture_deploy_ops publish-image
    ops_ec=$?
    set -e
    [[ "${ops_ec}" -eq 0 ]] || exit "${ops_ec}"
    echo "${report}" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if not d.get('blocked') else 3)" || exit 3
    echo "Publish-image plan validated — push gated by NOVA_AZURE_LIVE_MUTATIONS"
    exit 0
    ;;

  deploy-app)
    [[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED}" == "1" ]] || exit 3
    for v in NOVA_CONTAINER_IMAGE_DIGEST NOVA_ENTRA_TENANT_ID NOVA_ENTRA_CLIENT_ID NOVA_ENTRA_CLIENT_SECRET NOVA_A2A_DELEGATION_SIGNING_KEY; do
      [[ -n "${!v:-}" ]] || { echo "Missing ${v}" >&2; exit 3; }
    done
    export NOVA_DEPLOY_MODE=deploy-app
    set +e
    capture_deploy_ops execute-stage2
    ops_ec=$?
    set -e
    [[ "${ops_ec}" -eq 0 ]] || exit "${ops_ec}"
    echo "${report}" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if not d.get('blocked') else 3)" || exit 3
    if [[ "${NOVA_AZURE_LIVE_MUTATIONS}" == "1" && "${NOVA_M27A_HARD_STOP}" != "1" ]]; then
      echo "Stage 2 live deployment executed (Easy Auth verified before ingress)"
    else
      echo "Stage 2 command plan validated — ingress follows Easy Auth probe"
    fi
    exit 0
    ;;

  validate)
    [[ -n "${NOVA_SMOKE_BASE_URL:-}" ]] || { echo "Set NOVA_SMOKE_BASE_URL" >&2; exit 2; }
    "${ROOT}/scripts/azure-smoke.sh"
    ;;

  *)
    echo "Unknown NOVA_DEPLOY_MODE=${MODE}" >&2
    exit 2
    ;;
esac