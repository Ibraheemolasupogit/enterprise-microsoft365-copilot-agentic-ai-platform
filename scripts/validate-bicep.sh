#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAIN="${ROOT}/infrastructure/bicep/main.bicep"
if command -v az >/dev/null 2>&1; then
  az bicep build --file "${MAIN}" --stdout >/dev/null
  echo "Bicep compile OK (az bicep)"
  exit 0
fi
if command -v bicep >/dev/null 2>&1; then
  bicep build "${MAIN}" --stdout >/dev/null
  echo "Bicep compile OK (bicep CLI)"
  exit 0
fi
echo "No Bicep compiler available — compile not verified" >&2
exit 2