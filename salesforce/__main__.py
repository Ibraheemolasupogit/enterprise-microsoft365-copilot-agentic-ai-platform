"""Generate M15 Salesforce interoperability evidence artefacts."""

from __future__ import annotations

import json

from salesforce.paths import DATA_DIR, OUTPUT_DIR, REFERENCE_DIR, SF_DB
from salesforce.scenario_b import SalesforceScenarioB
from salesforce.scenario_g import SalesforceScenarioG
from salesforce.store.database import SalesforceDatabase


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scenario_b = SalesforceScenarioB().run()
    scenario_g = SalesforceScenarioG().run()
    _write("scenario_b_salesforce_interoperability.json", scenario_b)
    _write("scenario_g_partner_coordination.json", scenario_g)

    mappings = json.loads((DATA_DIR / "field_mappings.json").read_text(encoding="utf-8"))
    mappings["live_salesforce_metadata_import"] = False
    _write("salesforce_field_mapping_manifest.json", mappings)

    security = json.loads((DATA_DIR / "security_roles.json").read_text(encoding="utf-8"))
    _write("salesforce_security_manifest.json", security)

    refs = {
        "synthetic": True,
        "milestone": "M15",
        "live_salesforce_executed": False,
        "reference_artefacts": [
            str((REFERENCE_DIR / "object_field_mappings.reference.json").name),
            str((REFERENCE_DIR / "permission_sets.reference.json").name),
            str((REFERENCE_DIR / "rest_api_contracts.reference.json").name),
            str((REFERENCE_DIR / "power_automate_salesforce_connector.reference.json").name),
        ],
        "scenario_b_passed": bool(scenario_b.get("passed")),
        "scenario_g_passed": bool(scenario_g.get("passed")),
    }
    _write("salesforce_reference_manifest.json", refs)

    db = SalesforceDatabase(SF_DB)
    posture = {
        "synthetic": True,
        "milestone": "M15",
        "live_salesforce_executed": False,
        "scenario_b_passed": bool(scenario_b.get("passed")),
        "scenario_g_passed": bool(scenario_g.get("passed")),
        "sqlite_store_path": str(SF_DB),
        "schema_version": 2,
        "sf_case_count": db.count_rows("sf_case"),
        "integration_history_count": db.count_rows("sf_integration_history"),
    }
    _write("salesforce_operating_posture.json", posture)

    return 0 if scenario_b.get("passed") and scenario_g.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())