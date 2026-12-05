#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BICEP_DIR="${ROOT}/infrastructure/bicep"
shopt -s nullglob
files=(
  "${BICEP_DIR}/main.bicep"
  "${BICEP_DIR}/stage1-foundation.bicep"
  "${BICEP_DIR}/stage2-application.bicep"
)
compile() {
  local file="$1"
  if command -v az >/dev/null 2>&1; then
    az bicep build --file "${file}" --stdout >/dev/null
    echo "Bicep compile OK: ${file#${ROOT}/}"
    return 0
  fi
  if command -v bicep >/dev/null 2>&1; then
    bicep build "${file}" --stdout >/dev/null
    echo "Bicep compile OK: ${file#${ROOT}/}"
    return 0
  fi
  echo "No Bicep compiler available — compile not verified" >&2
  return 2
}
for f in "${files[@]}"; do
  compile "${f}"
done