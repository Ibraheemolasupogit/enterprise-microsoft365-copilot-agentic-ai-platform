from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CANONICAL_DATASET = REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json"
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
SIMULATION_STATE = PACKAGE_ROOT / "simulation" / "lifecycle_state.json"