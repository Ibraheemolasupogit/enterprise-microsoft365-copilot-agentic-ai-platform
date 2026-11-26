from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CANONICAL_DATASET = REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json"
SIMULATION_STATE = PACKAGE_ROOT / "simulation" / "simulation_state.json"
OUTPUT_DIR = PACKAGE_ROOT / "output"
PERMISSIONS_MATRIX = REPO_ROOT / "docs" / "m365" / "graph-permissions-matrix.md"