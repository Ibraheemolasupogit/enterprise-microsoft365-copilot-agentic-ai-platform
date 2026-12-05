#!/usr/bin/env bash
# Container Apps revision rollback procedure (M27 execution).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export NOVA_M27A_HARD_STOP="${NOVA_M27A_HARD_STOP:-1}"
export NOVA_AZURE_LIVE_MUTATIONS="${NOVA_AZURE_LIVE_MUTATIONS:-0}"

RG="${NOVA_ROLLBACK_RESOURCE_GROUP:-}"
APP="${NOVA_ROLLBACK_CONTAINER_APP:-}"
REVISION="${NOVA_ROLLBACK_REVISION:-}"

[[ -n "${RG}" && -n "${APP}" && -n "${REVISION}" ]] || {
  echo "Set NOVA_ROLLBACK_RESOURCE_GROUP, NOVA_ROLLBACK_CONTAINER_APP, NOVA_ROLLBACK_REVISION" >&2
  exit 2
}

PYTHONPATH=. python3 - <<'PY'
from azure_deployment.deploy_ops import build_rollback_commands, execute_plan
from azure_deployment.rollback_guards import evaluate_rollback_guards
import json
import os
import sys

guard = evaluate_rollback_guards(
    container_app_name=os.environ["NOVA_ROLLBACK_CONTAINER_APP"],
    target_revision_name=os.environ["NOVA_ROLLBACK_REVISION"],
    target_revision_image=os.environ.get("NOVA_ROLLBACK_REVISION_IMAGE", ""),
    easy_auth_enabled_on_target=os.environ.get("NOVA_ROLLBACK_EASY_AUTH_ENABLED", "1") == "1",
    deployment_id=os.environ.get("NOVA_DEPLOYMENT_ID", "DEPLOY-UNSET"),
)
if not guard.get("rollback_permitted"):
    print(json.dumps({"guard": guard, "blocked": True}, indent=2))
    sys.exit(1)
plans = build_rollback_commands(
    resource_group=os.environ["NOVA_ROLLBACK_RESOURCE_GROUP"],
    app_name=os.environ["NOVA_ROLLBACK_CONTAINER_APP"],
    revision_name=os.environ["NOVA_ROLLBACK_REVISION"],
)
report = execute_plan(
    plans,
    mode="rollback",
    guard_context={
        "subscription_id": os.environ.get("NOVA_EXPECTED_SUBSCRIPTION_ID", ""),
        "region": os.environ.get("NOVA_DEPLOY_REGION", "uksouth"),
        "environment_name": os.environ.get("NOVA_DEPLOY_ENV", "m27-demo"),
        "deployment_id": os.environ.get("NOVA_DEPLOYMENT_ID", "DEPLOY-UNSET"),
    },
)
print(json.dumps({"guard": guard, "plan": report}, indent=2, sort_keys=True))
sys.exit(0 if not report.get("blocked") else 3)
PY