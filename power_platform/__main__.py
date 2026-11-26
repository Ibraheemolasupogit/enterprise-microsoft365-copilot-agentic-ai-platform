"""Generate M13 Power Platform workflow evidence artefacts."""

from __future__ import annotations

import json

from copilot.operations_concierge.contracts import ToolInvocationPlan
from power_platform.paths import DATA_DIR, OUTPUT_DIR, WORKFLOW_DB
from power_platform.scenario_b import PowerPlatformScenarioB
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService


def _write(name: str, payload: dict) -> None:
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    db = WorkflowDatabase(WORKFLOW_DB)
    db.reset()
    workflow = WorkflowExecutionService(db)

    scenario = PowerPlatformScenarioB(database=db).run()
    _write("scenario_b_power_platform_workflow.json", scenario)

    procurement_examples = _run_procurement_samples(workflow)
    _write("procurement_workflow_samples.json", procurement_examples)

    contracts = json.loads((DATA_DIR / "dataverse_table_contracts.json").read_text(encoding="utf-8"))
    contracts["local_sqlite_store"] = str(WORKFLOW_DB.relative_to(WORKFLOW_DB.parents[1]))
    contracts["live_dataverse_tables_created"] = False
    _write("dataverse_table_contracts_manifest.json", contracts)

    security = json.loads((DATA_DIR / "security_roles.json").read_text(encoding="utf-8"))
    security["live_security_role_import"] = False
    _write("dataverse_security_roles_manifest.json", security)

    flows = {
        "synthetic": True,
        "disclaimer": "Reference Power Automate designs — not genuine exported cloud flows.",
        "milestone": "M13",
        "flow_references": [
            "power_platform/reference/automate/it-service-request-submission.reference.json",
            "power_platform/reference/automate/procurement-requisition-submission.reference.json",
            "power_platform/reference/automate/human-approval-routing.reference.json",
            "power_platform/reference/automate/approval-escalation-expiry.reference.json",
            "power_platform/reference/automate/workflow-failure-recovery.reference.json",
            "power_platform/reference/automate/dynamics-365-integration.reference.json",
        ],
        "power_apps_references": [
            "power_platform/reference/power_apps/request-submission-app.design.json",
            "power_platform/reference/power_apps/approval-interface.design.json",
        ],
        "official_export_validated": False,
    }
    _write("power_automate_reference_manifest.json", flows)

    posture = {
        "synthetic": True,
        "milestone": "M13",
        "live_power_platform_executed": False,
        "live_dataverse_mutation": False,
        "dynamics_persisted": False,
        "scenario_b_workflow_passed": bool(scenario.get("passed")),
        "sqlite_store_path": str(WORKFLOW_DB),
        "schema_version": 1,
    }
    _write("power_platform_operating_posture.json", posture)

    ok = bool(scenario.get("passed")) and procurement_examples.get("approved_path_passed")
    return 0 if ok else 1


def _run_procurement_samples(workflow: WorkflowExecutionService) -> dict:
    base_plan = ToolInvocationPlan(
        tool_id="procurement_request_prepare",
        transaction_kind="execute",
        parameters={
            "item_id": "INV-SYN-LAPTOP-14",
            "quantity": 2,
            "cost_centre_id": "CC-SYN-4401",
            "requisition_id": "REQ-SYN-DEMO-001",
            "idempotency_key": "m13-proc-approved",
        },
        action_version="1.0.0",
        requires_approval=True,
    )
    ok_inv, _ = workflow.inventory_validation("INV-SYN-LAPTOP-14", 2)
    approved = workflow.submit_procurement(
        plan=base_plan,
        role_id="ROLE-EMPLOYEE",
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        approval_status="approved",
        business_unit_id="BU-SYN-OPERATIONS",
        amount_gbp_est=2400.0,
        session_id="PROC-SESS-001",
    )
    rejected = workflow.submit_procurement(
        plan=ToolInvocationPlan(
            tool_id="procurement_request_prepare",
            transaction_kind="execute",
            parameters={**base_plan.parameters, "idempotency_key": "m13-proc-rejected"},
            action_version="1.0.0",
            requires_approval=True,
        ),
        role_id="ROLE-EMPLOYEE",
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        approval_status="rejected",
        business_unit_id="BU-SYN-OPERATIONS",
        amount_gbp_est=2400.0,
        session_id="PROC-SESS-002",
    )
    expired = workflow.submit_procurement(
        plan=ToolInvocationPlan(
            tool_id="procurement_request_prepare",
            transaction_kind="execute",
            parameters={**base_plan.parameters, "idempotency_key": "m13-proc-expired"},
            action_version="1.0.0",
            requires_approval=True,
        ),
        role_id="ROLE-EMPLOYEE",
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        approval_status="expired",
        business_unit_id="BU-SYN-OPERATIONS",
        amount_gbp_est=2400.0,
        session_id="PROC-SESS-003",
    )
    cancelled = workflow.submit_procurement(
        plan=ToolInvocationPlan(
            tool_id="procurement_request_prepare",
            transaction_kind="execute",
            parameters={**base_plan.parameters, "idempotency_key": "m13-proc-cancelled"},
            action_version="1.0.0",
            requires_approval=True,
        ),
        role_id="ROLE-EMPLOYEE",
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        approval_status="cancelled",
        business_unit_id="BU-SYN-OPERATIONS",
        amount_gbp_est=2400.0,
        session_id="PROC-SESS-004",
    )
    return {
        "synthetic": True,
        "inventory_validation_passed": ok_inv,
        "approved_path": approved.to_dict(),
        "rejected_path": rejected.to_dict(),
        "expired_path": expired.to_dict(),
        "cancelled_path": cancelled.to_dict(),
        "approved_path_passed": approved.status == "success",
        "dynamics_po_persisted": False,
    }


if __name__ == "__main__":
    raise SystemExit(main())