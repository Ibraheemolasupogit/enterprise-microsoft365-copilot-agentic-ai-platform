"""Filesystem paths for M15 Salesforce simulation."""

from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
REFERENCE_DIR = PACKAGE_ROOT / "reference"
RUNTIME_DIR = PACKAGE_ROOT / "runtime"
SF_DB = RUNTIME_DIR / "salesforce_store.db"
FIXTURES = DATA_DIR / "seed_fixtures.json"
ENTITY_CONTRACTS = DATA_DIR / "entity_contracts.json"
FIELD_MAPPINGS = DATA_DIR / "field_mappings.json"