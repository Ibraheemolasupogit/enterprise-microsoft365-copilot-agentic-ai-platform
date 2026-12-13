#!/usr/bin/env bash
# M27A.3 — native linux/amd64 validation orchestration (GitHub Actions ubuntu-latest).
# No Azure credentials, no ACR push, no deployment workflows.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ARTIFACT_DIR="${NOVA_CI_ARTIFACT_DIR:-$ROOT/ci-artifacts/native-amd64}"
IMAGE_TAG="${NOVA_IMAGE_TAG:-nova-agent-workload:m26-hardened}"
PLATFORM="${NOVA_CONTAINER_PLATFORM:-linux/amd64}"
export PYTHONPATH="${ROOT}"
export NOVA_IMAGE_TAG="${IMAGE_TAG}"

mkdir -p "${ARTIFACT_DIR}/scanner-raw"
LOG="${ARTIFACT_DIR}/ci-validation.log"
exec > >(tee -a "${LOG}") 2>&1

package_diagnostic_bundle() {
  local exit_code=$?
  local bundle="${ARTIFACT_DIR}/diagnostic-bundle"
  rm -rf "${bundle}"
  mkdir -p "${bundle}"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude 'deployment-candidate' --exclude 'diagnostic-bundle' "${ARTIFACT_DIR}/" "${bundle}/"
  else
    cp -R "${ARTIFACT_DIR}/." "${bundle}/" 2>/dev/null || true
    rm -rf "${bundle}/deployment-candidate" "${bundle}/diagnostic-bundle"
  fi
  echo "diagnostic_bundle=${bundle} exit_code=${exit_code}"
  return "${exit_code}"
}
trap package_diagnostic_bundle EXIT

echo "=== M27A.3 native AMD64 validation ==="
echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "git_sha=$(git rev-parse HEAD)"
echo "runner=$(uname -m) node=$(uname -n)"

python3 "${ROOT}/scripts/ci_record_image_provenance.py" \
  --artifact-dir "${ARTIFACT_DIR}" \
  --image-tag "${IMAGE_TAG}" \
  --platform "${PLATFORM}" \
  --phase pre_build

echo "--- container build (checked-out tree) ---"
chmod +x "${ROOT}/scripts/container-build.sh"
NOVA_IMAGE_TAG="${IMAGE_TAG}" NOVA_CONTAINER_PLATFORM="${PLATFORM}" "${ROOT}/scripts/container-build.sh"

IMAGE_ID="$(docker image inspect "${IMAGE_TAG}" --format '{{.Id}}')"
echo "built_image_id=${IMAGE_ID}"
DEPLOY_SHORT="$(git rev-parse --short=7 HEAD)"
DEPLOY_CANDIDATE_TAG="nova-agent-workload:m27-deploy-${DEPLOY_SHORT}"
docker tag "${IMAGE_TAG}" "${DEPLOY_CANDIDATE_TAG}"
echo "deployment_candidate_tag=${DEPLOY_CANDIDATE_TAG}"

python3 "${ROOT}/scripts/ci_record_image_provenance.py" \
  --artifact-dir "${ARTIFACT_DIR}" \
  --image-tag "${IMAGE_TAG}" \
  --platform "${PLATFORM}" \
  --phase post_build \
  --image-id "${IMAGE_ID}"

echo "--- Trivy (updated DB) ---"
trivy image --download-db-only
TRIVY_IMG_EC=0
trivy image --scanners vuln --severity HIGH,CRITICAL --format json \
  --output "${ARTIFACT_DIR}/scanner-raw/trivy_image.json" "${IMAGE_TAG}" || TRIVY_IMG_EC=$?
TRIVY_DF_EC=0
trivy config --severity HIGH,CRITICAL --format json \
  --output "${ARTIFACT_DIR}/scanner-raw/trivy_dockerfile.json" "${ROOT}/Dockerfile" || TRIVY_DF_EC=$?
echo "trivy_image_exit=${TRIVY_IMG_EC} trivy_dockerfile_exit=${TRIVY_DF_EC}"

echo "--- Syft SBOM ---"
if command -v syft >/dev/null 2>&1; then
  syft scan "${IMAGE_TAG}" -o json > "${ARTIFACT_DIR}/scanner-raw/syft_sbom.json"
else
  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
    anchore/syft:latest "${IMAGE_TAG}" -o json > "${ARTIFACT_DIR}/scanner-raw/syft_sbom.json"
fi

echo "--- pip-audit ---"
pip install -q -r integration/requirements-mcp.txt -r multi_agent/requirements-a2a.txt
pip install -q pip-audit
PIP_AUDIT_EC=0
pip-audit -r integration/requirements-mcp.txt -r multi_agent/requirements-a2a.txt \
  --format json > "${ARTIFACT_DIR}/scanner-raw/pip_audit.json" || PIP_AUDIT_EC=$?
echo "pip_audit_exit=${PIP_AUDIT_EC}"

python3 "${ROOT}/scripts/ci_write_security_scan_summary.py" \
  --artifact-dir "${ARTIFACT_DIR}" \
  --image-tag "${IMAGE_TAG}" \
  --image-id "${IMAGE_ID}" \
  --trivy-image-exit "${TRIVY_IMG_EC}" \
  --trivy-dockerfile-exit "${TRIVY_DF_EC}" \
  --pip-audit-exit "${PIP_AUDIT_EC}"

# Ephemeral mirror for in-job gate checks only (not authoritative for Git commits).
mkdir -p azure_deployment/output
cp "${ARTIFACT_DIR}/m26_security_scan_summary.json" azure_deployment/output/m26_security_scan_summary.ci-mirror.json

if [[ "${TRIVY_IMG_EC}" -ne 0 ]]; then
  echo "BLOCKED: Trivy image scan failed"
  exit "${TRIVY_IMG_EC}"
fi
python3 -c "
import json, sys
s=json.load(open('${ARTIFACT_DIR}/m26_security_scan_summary.json'))
if s.get('security_gate',{}).get('deployment_threshold_breached'):
    print('BLOCKED: security gate', s['security_gate'].get('failure_reasons'))
    sys.exit(1)
if s.get('security_gate',{}).get('dockerfile_unresolved_ids'):
    print('BLOCKED: Dockerfile misconfigs', s['security_gate'].get('dockerfile_unresolved_ids'))
    sys.exit(1)
"

echo "--- container runtime assurance ---"
ASSURANCE_EC=0
NOVA_CI_NATIVE_AMD64=1 NOVA_CONTAINER_ASSURANCE_DIAG_DIR="${ARTIFACT_DIR}/assurance-diagnostics" \
  bash "${ROOT}/scripts/m26-container-runtime-assurance.sh" || ASSURANCE_EC=$?
cp -f azure_deployment/output/m26_container_runtime_evidence.json \
  "${ARTIFACT_DIR}/m26_container_runtime_evidence.json" 2>/dev/null || true
if [[ "${ASSURANCE_EC}" -ne 0 ]]; then
  echo "BLOCKED: container runtime assurance exit=${ASSURANCE_EC}"
  exit "${ASSURANCE_EC}"
fi

python3 scripts/provision_ephemeral_delegation_signing_key.py --write-github-env 2>/dev/null || true
if [[ -z "${NOVA_A2A_DELEGATION_SIGNING_KEY:-}" ]]; then
  export NOVA_A2A_DELEGATION_SIGNING_KEY="$(
    python3 scripts/provision_ephemeral_delegation_signing_key.py --shell-snippet \
      | sed -n \"s/^NOVA_A2A_SIGNING_MATERIAL='\\(.*\\)'/\\1/p\" | head -1
  )"
fi

echo "--- unit regression ---"
UNIT_EC=0
python3 -m unittest discover -s tests -q || UNIT_EC=$?
echo "unittest_exit=${UNIT_EC}" | tee "${ARTIFACT_DIR}/unittest_result.txt"
[[ "${UNIT_EC}" -eq 0 ]] || exit "${UNIT_EC}"

export NOVA_DELIVERY_REGRESSION_VERIFIED=1
echo "--- validate-repo (ephemeral output mirror for in-job gates only) ---"
cp -f "${ARTIFACT_DIR}/m26_security_scan_summary.json" azure_deployment/output/m26_security_scan_summary.json
VALIDATE_EC=0
./scripts/validate-repo.sh || VALIDATE_EC=$?
echo "validate_repo_exit=${VALIDATE_EC}" | tee "${ARTIFACT_DIR}/validate_repo_result.txt"
cp azure_deployment/output/m26_assurance_gate.json "${ARTIFACT_DIR}/m26_assurance_gate.ci-mirror.json" 2>/dev/null || true

echo "finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [[ "${VALIDATE_EC}" -eq 0 ]]; then
  echo "--- deployment candidate export (all gates passed) ---"
  EXPORT_IMAGE_ID="$(docker image inspect "${IMAGE_TAG}" --format '{{.Id}}')"
  if [[ "${EXPORT_IMAGE_ID}" != "${IMAGE_ID}" ]]; then
    echo "BLOCKED: image ID drift between build and export (built=${IMAGE_ID} export=${EXPORT_IMAGE_ID})" >&2
    exit 4
  fi
  python3 "${ROOT}/scripts/ci_export_deployment_candidate.py" \
    --artifact-dir "${ARTIFACT_DIR}" \
    --image-tag "${IMAGE_TAG}" \
    --expected-image-id "${IMAGE_ID}" \
    --workflow-run-id "${GITHUB_RUN_ID:-}"
  echo "deployment_candidate_exported=1"
fi

echo "image_id=${IMAGE_ID}"
exit "${VALIDATE_EC}"