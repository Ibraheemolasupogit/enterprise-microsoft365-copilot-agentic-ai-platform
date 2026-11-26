"""Run M5 inventory and onboarding dry-run."""

from m365.inventory.report import write_inventory_report
from m365.onboarding.workflow import OnboardingWorkflow
from m365.paths import OUTPUT_DIR


def main() -> int:
    inv_path = write_inventory_report()
    wf = OnboardingWorkflow()
    plan = wf.plan(
        request_id="AAR-SYN-ONBOARD-001",
        employee_id="STAFF-SYN-00048",
        hr_approved=True,
        dry_run=True,
    )
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plan_path = OUTPUT_DIR / "onboarding_plan_example.json"
    plan_path.write_text(
        __import__("json").dumps(plan.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {inv_path}")
    print(f"Wrote {plan_path}")
    print(f"Plan errors: {plan.errors}")
    return 0 if not plan.errors else 1


if __name__ == "__main__":
    raise SystemExit(main())