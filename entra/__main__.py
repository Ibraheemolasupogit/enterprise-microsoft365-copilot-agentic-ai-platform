"""Generate M6 evaluation reports and run security scenarios."""

from __future__ import annotations

import json

from entra.paths import OUTPUT_DIR
from entra.scenarios.runner import SecurityScenarioRunner, gap_control_mapping


def main() -> int:
    runner = SecurityScenarioRunner()
    results = runner.run_all()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scenario_path = OUTPUT_DIR / "security_scenario_results.json"
    scenario_path.write_text(
        json.dumps([r.to_dict() for r in results], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    gap_path = OUTPUT_DIR / "gap_simulation_mapping.json"
    gap_path.write_text(json.dumps(gap_control_mapping(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    failed = [r for r in results if not r.passed]
    print(f"Wrote {scenario_path}")
    print(f"Wrote {gap_path}")
    print(f"Scenarios passed: {len(results) - len(failed)}/{len(results)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())