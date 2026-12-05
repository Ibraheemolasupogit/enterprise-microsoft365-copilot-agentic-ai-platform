#!/usr/bin/env bash
# Mock Azure CLI wrapper — invoked as NOVA_AZURE_CLI_WRAPPER with full az argv tail.
set -euo pipefail
LOG="${NOVA_MOCK_AZ_LOG:-/dev/null}"
printf '%s\n' "$*" >>"${LOG}"

[[ "${1:-}" == "az" ]] && shift

case "${1:-}" in
  account)
    exit 0 ;;
  deployment)
    if [[ "${2:-}" == "group" && "${3:-}" == "list" ]]; then echo '["nova-stage2-demo"]'; fi
    exit 0 ;;
  acr)
    if [[ "${2:-}" == "repository" ]]; then
      echo "sha256:mockdigest000000000000000000000000000000000000000000000000000000"
    elif [[ "${2:-}" == "login" ]]; then
      :
    fi
    exit 0 ;;
  group)
  if [[ "${3:-}" == "exists" ]]; then echo "false"; fi
    exit 0 ;;
  containerapp)
    if [[ "${3:-}" == "auth" ]]; then
      echo '{"platform":{"enabled":true}}'
    else
      echo '{"properties":{"active":true,"configuration":{"ingress":{"external":true}}}}'
    fi
    exit 0 ;;
  resource)
    echo '[{"name":"ca-nova","type":"Microsoft.App/containerApps","tags":{"deployment_id":"DEPLOY-MOCK-001","programme":"enterprise-microsoft365-copilot-agentic-ai-platform","teardown_planned":"M28"}}]'
    exit 0 ;;
esac

echo "mock: unhandled: $*" >&2
exit 2