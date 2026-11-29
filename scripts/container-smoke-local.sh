#!/usr/bin/env bash
# Local container smoke (health/readiness) — does not deploy to Azure.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
IMAGE_TAG="${NOVA_IMAGE_TAG:-nova-agent-workload:m26}"
HOST_PORT="${NOVA_SMOKE_PORT:-18080}"
CID="$(docker run --rm -d -p "127.0.0.1:${HOST_PORT}:8080" -e NOVA_RUNTIME_MODE=cloud "${IMAGE_TAG}")"
trap 'docker stop "${CID}" >/dev/null 2>&1 || true' EXIT
for _ in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:${HOST_PORT}/healthz" >/dev/null; then
    curl -sf "http://127.0.0.1:${HOST_PORT}/readyz"
    echo
    exit 0
  fi
  sleep 1
done
echo "Smoke test timed out" >&2
exit 1