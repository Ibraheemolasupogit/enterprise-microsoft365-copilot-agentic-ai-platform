"""Canonical paths for assessment inputs and outputs."""

from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE_ROOT.parent
DATA_ROOT = PACKAGE_ROOT / "data"
OUTPUT_ROOT = PACKAGE_ROOT / "output"

ESTATE_FILES = {
    "tenant": DATA_ROOT / "estate" / "tenant.json",
    "licensing": DATA_ROOT / "estate" / "licensing.json",
    "entra": DATA_ROOT / "estate" / "entra.json",
    "intune": DATA_ROOT / "estate" / "intune.json",
    "collaboration": DATA_ROOT / "estate" / "collaboration.json",
    "defender_purview": DATA_ROOT / "estate" / "defender_purview.json",
    "power_platform": DATA_ROOT / "estate" / "power_platform.json",
    "dynamics": DATA_ROOT / "estate" / "dynamics.json",
    "integrations": DATA_ROOT / "estate" / "integrations.json",
}

MATURITY_FILES = {
    "dimensions": DATA_ROOT / "maturity" / "dimensions.json",
    "controls": DATA_ROOT / "maturity" / "control_assessments.json",
}

GAP_FILE = DATA_ROOT / "gaps" / "copilot_readiness_gaps.json"
PROCESS_FILE = DATA_ROOT / "processes" / "business_processes.json"
BASELINE_FILE = DATA_ROOT / "baseline" / "value_baseline.json"

M3_DIR = DATA_ROOT / "m3"
M3_REMEDIATION_FILE = M3_DIR / "remediation_plan.json"
M3_ADOPTION_FILE = M3_DIR / "adoption_waves.json"
M3_COMPONENTS_FILE = M3_DIR / "architecture_components.json"
M3_TRACEABILITY_OUTPUT = OUTPUT_ROOT / "m3_traceability_report.json"

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
