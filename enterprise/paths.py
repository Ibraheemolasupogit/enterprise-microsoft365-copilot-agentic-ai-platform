from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
SCHEMAS_DIR = PACKAGE_ROOT / "schemas"
OUTPUT_DIR = PACKAGE_ROOT / "output"
ADVERSARIAL_DIR = PACKAGE_ROOT / "adversarial"
CANONICAL_DATASET = OUTPUT_DIR / "canonical_dataset.json"
MANIFEST_FILE = OUTPUT_DIR / "manifest.json"
SCENARIO_TRACEABILITY = OUTPUT_DIR / "scenario_traceability.json"
ADVERSARIAL_SAMPLES = ADVERSARIAL_DIR / "invalid_records.json"
SOR_MAPPING = SCHEMAS_DIR / "system_of_record_mapping.json"
CANONICAL_SCHEMA = SCHEMAS_DIR / "canonical_schema.json"