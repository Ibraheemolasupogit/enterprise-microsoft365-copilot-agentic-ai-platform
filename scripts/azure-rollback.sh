#!/usr/bin/env bash
# Container Apps revision rollback procedure (M27 execution).
set -euo pipefail
RG="${NOVA_ROLLBACK_RESOURCE_GROUP:-}"
APP="${NOVA_ROLLBACK_CONTAINER_APP:-}"
REVISION="${NOVA_ROLLBACK_REVISION:-}"
if [[ -z "${RG}" || -z "${APP}" || -z "${REVISION}" ]]; then
  echo "Set NOVA_ROLLBACK_RESOURCE_GROUP, NOVA_ROLLBACK_CONTAINER_APP, NOVA_ROLLBACK_REVISION" >&2
  exit 2
fi
if [[ "${NOVA_CLOUD_PROVISIONING_AUTHORISED:-0}" != "1" ]]; then
  echo "Rollback not authorised in M26" >&2
  exit 3
fi
echo "Would activate revision ${REVISION} on ${APP} — not executed in M26"
exit 3