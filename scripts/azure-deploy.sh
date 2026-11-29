#!/usr/bin/env bash
# Governed Azure deployment entry point — requires explicit human authorisation (M27).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED:-0}" != "1" ]]; then
  echo "BLOCKED: NOVA_CLOUD_PROVISIONING_AUTHORISED is not set to 1" >&2
  exit 3
fi
SUBSCRIPTION_ID="${NOVA_EXPECTED_SUBSCRIPTION_ID:-}"
REGION="${NOVA_DEPLOY_REGION:-uksouth}"
ENV_NAME="${NOVA_DEPLOY_ENV:-m27-demo}"
RG="rg-nova-m28-${ENV_NAME}-${REGION}"
echo "Preflight guards: subscription=${SUBSCRIPTION_ID:-unset} region=${REGION} rg=${RG}"
if [[ -z "${SUBSCRIPTION_ID}" ]]; then
  echo "Set NOVA_EXPECTED_SUBSCRIPTION_ID before deployment" >&2
  exit 3
fi
az account set --subscription "${SUBSCRIPTION_ID}"
az deployment sub what-if \
  --location "${REGION}" \
  --template-file "${ROOT}/infrastructure/bicep/main.bicep" \
  --parameters environmentName="${ENV_NAME}" location="${REGION}" expectedSubscriptionId="${SUBSCRIPTION_ID}"
echo "What-if complete — live create not executed by this script until M27 checkpoint."