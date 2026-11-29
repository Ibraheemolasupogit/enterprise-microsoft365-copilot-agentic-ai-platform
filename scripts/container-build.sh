#!/usr/bin/env bash
# Build the NOVA agent workload image for linux/amd64 (Azure target).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
IMAGE_TAG="${NOVA_IMAGE_TAG:-nova-agent-workload:m26}"
PLATFORM="${NOVA_CONTAINER_PLATFORM:-linux/amd64}"
echo "Building ${IMAGE_TAG} for ${PLATFORM}"
docker buildx build --platform "${PLATFORM}" -t "${IMAGE_TAG}" "${ROOT}"
echo "Build complete: ${IMAGE_TAG}"