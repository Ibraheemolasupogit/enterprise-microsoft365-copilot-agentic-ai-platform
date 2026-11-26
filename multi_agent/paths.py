"""Filesystem paths for M17 multi-agent orchestration."""

from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
RUNTIME_DIR = PACKAGE_ROOT / "runtime"
ORCHESTRATION_DB = RUNTIME_DIR / "orchestration_store.db"
INTEGRATION_WORKFLOW_DB = REPO_ROOT / "integration" / "runtime" / "integration_workflow.db"