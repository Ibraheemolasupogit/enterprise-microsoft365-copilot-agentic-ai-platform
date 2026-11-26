from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent
CANONICAL_DATASET = REPO_ROOT / "enterprise" / "output" / "canonical_dataset.json"
DATA_DIR = PACKAGE_ROOT / "data"
OUTPUT_DIR = PACKAGE_ROOT / "output"
AGENT_PACKAGE_DIR = PACKAGE_ROOT / "agent_package" / "nova-policy-knowledge"
STUDIO_PACKAGE_DIR = PACKAGE_ROOT / "studio_package" / "nova-operations-concierge"
M2_REPORT_CACHED = REPO_ROOT / "assessment" / "output" / "current_state_assessment.json"
M8_READINESS = REPO_ROOT / "defender" / "output" / "copilot_information_security_readiness.json"
M3_WAVES = REPO_ROOT / "assessment" / "data" / "m3" / "adoption_waves.json"
M3_REMEDIATION = REPO_ROOT / "assessment" / "data" / "m3" / "remediation_plan.json"