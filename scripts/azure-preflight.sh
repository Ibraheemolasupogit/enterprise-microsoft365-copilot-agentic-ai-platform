#!/usr/bin/env bash
# azure-preflight.sh — read-only Azure CLI preflight for M25
# Usage: ./scripts/azure-preflight.sh
# Never registers providers, changes subscription, assigns roles or creates resources.
# Does not print raw subscription IDs, tenant IDs or user principal names.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "M25 Azure preflight (read-only) — $(date -u +"%Y-%m-%dT%H:%M:%SZ")"

if ! command -v az >/dev/null 2>&1; then
  echo "BLOCKER: Azure CLI (az) not found in PATH"
  echo "Continuing with offline assessment via python3 -m azure_deployment"
  PYTHONPATH=. python3 -m azure_deployment
  exit $?
fi

echo "Azure CLI version:"
az version -o table 2>/dev/null || az version

echo "Authentication check (subscription name and state only):"
if ! az account show --query "{subscription:name, state:state, tenantDisplayName:tenantDisplayName}" -o table 2>/dev/null; then
  echo "BLOCKER: not authenticated — run az login only with explicit human approval"
fi

echo "Sanitised provider snapshot (Microsoft.App, Microsoft.ContainerRegistry):"
az provider show -n Microsoft.App --query "{namespace:namespace, state:registrationState}" -o table 2>/dev/null || true
az provider show -n Microsoft.ContainerRegistry --query "{namespace:namespace, state:registrationState}" -o table 2>/dev/null || true

PYTHONPATH=. python3 -m azure_deployment
exit $?