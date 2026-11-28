"""Filesystem paths for M20 agent evaluation."""

from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
DOCS_DIR = REPO_ROOT / "docs" / "agent-evaluation"
RUNTIME_DIR = PACKAGE_ROOT / "runtime"