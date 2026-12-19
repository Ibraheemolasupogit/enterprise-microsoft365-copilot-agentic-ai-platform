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
    elif [[ "${2:-}" == "manifest" ]]; then
      if [[ "${3:-}" == "show-metadata" ]]; then
        if printf '%s\n' "$*" | grep -q '@'; then
          cat <<'JSON'
{
  "digest": "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813",
  "config": {
    "digest": "sha256:b07fc5c9b457eab486cbbc0a804b3493ac6b462f6a8e4518f6d0a1bb651e87d8"
  }
}
JSON
        else
          cat <<'JSON'
{
  "digest": "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813"
}
JSON
        fi
      elif [[ "${3:-}" == "show" ]]; then
        if printf '%s\n' "$*" | grep -q '@'; then
          cat <<'JSON'
{
  "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
  "config": {
    "digest": "sha256:b07fc5c9b457eab486cbbc0a804b3493ac6b462f6a8e4518f6d0a1bb651e87d8"
  }
}
JSON
        else
          cat <<'JSON'
{
  "mediaType": "application/vnd.oci.image.index.v1+json",
  "manifests": [
    {
      "digest": "sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813",
      "platform": { "architecture": "amd64", "os": "linux" }
    }
  ]
}
JSON
        fi
      fi
    elif [[ "${2:-}" == "login" ]]; then
      :
    fi
    exit 0 ;;
  group)
  if [[ "${3:-}" == "exists" ]]; then echo "false"; fi
    exit 0 ;;
  containerapp)
    if [[ "${3:-}" == "auth" ]]; then
      cat <<'JSON'
{
  "platform": { "enabled": true },
  "globalValidation": { "unauthenticatedClientAction": "Return401" },
  "httpSettings": { "requireHttps": true }
}
JSON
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