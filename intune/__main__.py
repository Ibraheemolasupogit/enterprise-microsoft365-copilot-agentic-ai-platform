"""Generate M7 endpoint inventory, compliance evidence and Scenario B output."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from intune.app_mgmt.policies import ApplicationManagementCatalogue
from intune.compliance.engine import CompliancePolicyEngine
from intune.graph.mock_provider import MockIntuneGraphProvider
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.paths import OUTPUT_DIR
from intune.scenarios.scenario_b import ClinicalLaptopFailureScenario
from intune.simulation.state import DeviceSimulationState


def main() -> int:
    catalogue = DeviceInventoryCatalogue()
    engine = CompliancePolicyEngine(catalogue=catalogue)
    provider = MockIntuneGraphProvider(catalogue=catalogue)
    apps = ApplicationManagementCatalogue()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    inventory = {
        "synthetic": True,
        "disclaimer": "Mock Intune inventory — not a live tenant export.",
        "managed_devices_count": len(catalogue.list_managed_devices()),
        "graph_sample": provider.invoke("managed_devices"),
        "equipment_assets": catalogue.list_equipment_assets(),
    }
    inv_path = OUTPUT_DIR / "endpoint_inventory_report.json"
    inv_path.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    compliance_results = []
    for dev in catalogue.list_managed_devices():
        if dev.device_id in ("DEV-SYN-00007", "DEV-SYN-00001", "DEV-SYN-00008"):
            compliance_results.append(engine.assess(dev.device_id).to_dict())
    comp_path = OUTPUT_DIR / "compliance_assessment_report.json"
    comp_path.write_text(
        json.dumps(
            {
                "synthetic": True,
                "policy_conflicts": engine.detect_policy_conflicts(),
                "assessments": compliance_results,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    with tempfile.TemporaryDirectory() as tmp:
        sim = DeviceSimulationState(Path(tmp) / "device_state.json")
        workflow = DeviceLifecycleWorkflow(simulation=sim)
        lifecycle_demo = workflow.assess_compliance("DEV-SYN-00001")
        scenario = ClinicalLaptopFailureScenario(workflow=workflow)
        scenario_result = scenario.run()

        scen_path = OUTPUT_DIR / "scenario_b_endpoint_evidence.json"
        scen_path.write_text(
            json.dumps(scenario_result.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        lifecycle_path = OUTPUT_DIR / "lifecycle_sample.json"
        lifecycle_path.write_text(
            json.dumps(lifecycle_demo.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    app_path = OUTPUT_DIR / "application_management_catalogue.json"
    app_path.write_text(
        json.dumps(
            {
                "synthetic": True,
                "assignment_policies": apps.assignment_policies(),
                "deployment_rings": apps.deployment_rings(),
                "update_management": apps.update_management(),
                "endpoint_security_configurations": apps.endpoint_security_configurations(),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {inv_path}")
    print(f"Wrote {comp_path}")
    print(f"Wrote {scen_path}")
    print(f"Wrote {lifecycle_path}")
    print(f"Wrote {app_path}")
    return 0 if scenario_result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())