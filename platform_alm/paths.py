"""Repository paths for M21 platform ALM."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(__file__).resolve().parent / "data"
DOCS_DIR = REPO_ROOT / "docs" / "delivery"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
RUNTIME_DIR = Path(__file__).resolve().parent / "runtime"