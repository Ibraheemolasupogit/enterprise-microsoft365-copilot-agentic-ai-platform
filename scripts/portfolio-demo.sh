#!/usr/bin/env bash
# portfolio-demo.sh — M24 bounded portfolio demonstration entry point
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

MODE="${1:-quick}"
case "$MODE" in
  quick)
    exec python3 -m portfolio_assurance --quick-demo
    ;;
  evidence)
    exec python3 -m portfolio_assurance --evidence-demo
    ;;
  assurance)
    exec python3 -m portfolio_assurance
    ;;
  *)
    echo "Usage: $0 [quick|evidence|assurance]" >&2
    exit 2
    ;;
esac