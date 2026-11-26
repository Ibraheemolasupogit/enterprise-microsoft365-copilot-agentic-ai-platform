from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CANONICAL_DATASET = REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json"
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
REFERENCE_DIR = PACKAGE_ROOT / "reference"
RUNTIME_DIR = PACKAGE_ROOT / "runtime"
DYNAMICS_DB = RUNTIME_DIR / "dynamics_store.db"
M13_WORKFLOW_DB = REPO_ROOT / "power_platform" / "runtime" / "workflow_store.db"