"""Generate M14 Dynamics 365 healthcare operations evidence artefacts."""

from __future__ import annotations

import json

from dynamics365.paths import DATA_DIR, DYNAMICS_DB, OUTPUT_DIR, REFERENCE_DIR
from dynamics365.scenario_b import DynamicsScenarioB
from dynamics365.store.database import DynamicsDatabase


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scenario = DynamicsScenarioB().run()
    _write("scenario_b_dynamics365_operations.json", scenario)

    security = json.loads((DATA_DIR / "security_roles.json").read_text(encoding="utf-8"))
    security["live_dynamics_role_import"] = False
    _write("dynamics_security_roles_manifest.json", security)

    catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
    catalog["live_supply_chain_sync"] = False
    _write("dynamics_inventory_manifest.json", catalog)

    refs = {
        "synthetic": True,
        "milestone": "M14",
        "live_dynamics_executed": False,
        "reference_artefacts": [
            str((REFERENCE_DIR / "customer_service.case.reference.json").relative_to(REFERENCE_DIR.parent)),
            str((REFERENCE_DIR / "field_service.workorder.reference.json").relative_to(REFERENCE_DIR.parent)),
            str((REFERENCE_DIR / "scm_finance.procurement.reference.json").relative_to(REFERENCE_DIR.parent)),
            str((REFERENCE_DIR / "business_central.alt_erp.reference.json").relative_to(REFERENCE_DIR.parent)),
            str((REFERENCE_DIR / "customer_voice.survey.reference.json").relative_to(REFERENCE_DIR.parent)),
            str((REFERENCE_DIR / "power_automate" / "case-to-workorder.reference.json").relative_to(REFERENCE_DIR.parent)),
        ],
    }
    _write("dynamics_reference_manifest.json", refs)

    db = DynamicsDatabase(DYNAMICS_DB)
    posture = {
        "synthetic": True,
        "milestone": "M14",
        "live_dynamics_executed": False,
        "scenario_b_passed": bool(scenario.get("passed")),
        "sqlite_store_path": str(DYNAMICS_DB),
        "schema_version": 1,
        "case_count": db.count_rows("d365_case"),
        "m15_outbound_events": db.count_rows("d365_outbound_event"),
    }
    _write("dynamics_operating_posture.json", posture)

    return 0 if scenario.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())