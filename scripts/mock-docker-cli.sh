#!/usr/bin/env bash
# Mock Docker CLI for publish-image guarded execution tests (no registry mutations).
set -euo pipefail
LOG="${NOVA_MOCK_DOCKER_LOG:-/dev/null}"
printf '%s\n' "$*" >>"${LOG}"
case "${1:-}" in
  tag|push)
    exit 0 ;;
  *)
    echo "mock-docker: unhandled: $*" >&2
    exit 2 ;;
esac