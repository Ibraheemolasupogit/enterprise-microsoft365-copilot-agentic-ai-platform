"""Generate M8 Defender, Purview, oversharing and Copilot readiness evidence."""

from __future__ import annotations

import json

from defender.correlation.engine import IncidentCorrelationEngine
from defender.graph.mock_provider import MockDefenderGraphProvider, load_graph_permissions_matrix
from defender.paths import OUTPUT_DIR
from defender.readiness.evaluator import CopilotInformationSecurityReadiness
from defender.scenarios.scenario_e import SecurityIncidentScenarioE
from purview.engine import InformationGovernanceEngine
from purview.paths import OUTPUT_DIR as PURVIEW_OUTPUT
from sharepoint.oversharing.engine import OversharingAssessmentEngine


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    PURVIEW_OUTPUT.mkdir(parents=True, exist_ok=True)

    correlation = IncidentCorrelationEngine()
    graph = MockDefenderGraphProvider()
    purview = InformationGovernanceEngine()
    oversharing = OversharingAssessmentEngine()
    readiness = CopilotInformationSecurityReadiness()
    scenario = SecurityIncidentScenarioE()

    incident_path = OUTPUT_DIR / "incident_correlation_report.json"
    incident_path.write_text(
        json.dumps(correlation.to_evidence(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    graph_path = OUTPUT_DIR / "defender_graph_security_sample.json"
    graph_path.write_text(
        json.dumps(
            {
                "synthetic": True,
                "alerts": graph.invoke("security_alerts"),
                "incidents": graph.invoke("security_incidents"),
                "permissions_matrix": load_graph_permissions_matrix(),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    purview_path = PURVIEW_OUTPUT / "purview_governance_inventory.json"
    purview_path.write_text(
        json.dumps(purview.scan_corpus(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    overshare_path = OUTPUT_DIR / "oversharing_assessment_report.json"
    overshare_path.write_text(
        json.dumps(oversharing.run_assessment(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    scenario_result = scenario.run()
    scenario_path = OUTPUT_DIR / "scenario_e_security_incident.json"
    scenario_path.write_text(
        json.dumps(scenario_result.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    readiness_path = OUTPUT_DIR / "copilot_information_security_readiness.json"
    readiness_path.write_text(
        json.dumps(readiness.evaluate(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {incident_path}")
    print(f"Wrote {graph_path}")
    print(f"Wrote {purview_path}")
    print(f"Wrote {overshare_path}")
    print(f"Wrote {scenario_path}")
    print(f"Wrote {readiness_path}")
    return 0 if scenario_result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())