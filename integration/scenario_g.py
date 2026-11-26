"""Scenario G — partner coordination via REST/MCP with cross-partner denial."""

from __future__ import annotations

import json
import tempfile
import uuid
from pathlib import Path
from typing import Any

from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.store.database import DynamicsDatabase
from integration.authorization.transport import TransportIdentity
from integration.services.enterprise_operations import EnterpriseOperationsService
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.paths import DATA_DIR as SF_DATA
from salesforce.paths import FIXTURES
from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
from salesforce.store.database import SalesforceDatabase


class IntegrationScenarioG:
    SCENARIO_KEY = "SCEN-G-partner-coordination-m16"

    def run(self) -> dict[str, Any]:
        correlation_id = f"CORR-M16-G-{uuid.uuid4().hex[:8].upper()}"
        fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
        default_partner = fixtures["default_partner_account_id"]

        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            sf_path = Path(tmp) / "sf.db"
            d365 = DynamicsDatabase(d365_path)
            d365.reset()
            sf = SalesforceDatabase(sf_path)
            sf.reset()
            sf.seed_from_fixtures(fixtures)

            from dynamics365.paths import DATA_DIR as D365_DATA

            catalog = json.loads((D365_DATA / "inventory_catalog.json").read_text(encoding="utf-8"))
            budgets = json.loads((D365_DATA / "finance_budgets.json").read_text(encoding="utf-8"))
            d365.seed_inventory_from_catalog(catalog["items"])
            d365.seed_finance_budgets(budgets["budget_lines"])

            from dynamics365.customer_service import CustomerServiceCaseService

            case_svc = CustomerServiceCaseService(d365)
            created = case_svc.create_case_from_m13(
                source_event_id=f"EVT-M16-G-{uuid.uuid4().hex[:8]}",
                title="Partner coordination MCP test",
                category="partner_coordination",
                device_id="DEV-SYN-00007",
                requester_employee_id="STAFF-SYN-00007",
                owner_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                correlation_id=correlation_id,
                actor_role="d365_integration",
                actor_employee_id="STAFF-SYN-00005",
                actor_business_unit_id="BU-SYN-IT",
            )
            case_id = created.case_id

            writer = M15OutboundEventWriter(d365)
            event_id = writer.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=case_id,
                    correlation_id=correlation_id,
                    title="Partner coordination MCP test",
                    status="active",
                    device_id="DEV-SYN-00007",
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            event_row = next(e for e in d365.list_unacknowledged_outbound_events() if e["event_id"] == event_id)
            processor = DynamicsToSalesforceOutboundProcessor(d365, sf, SqliteSalesforceProvider(sf))
            sync = processor.process_event(event_row)

            ops = EnterpriseOperationsService(dynamics_db=d365, salesforce_db=sf)
            employee_identity = TransportIdentity(
                employee_id="STAFF-SYN-00007",
                concierge_role_id="ROLE-EMPLOYEE",
                dynamics_role_logical_name="nova_employee",
                salesforce_role_logical_name="partner_field_engineer",
                agent_id=None,
                mcp_client_id="rest-test",
                service_principal_id=None,
                identity_kind="initiating_user",
                fixture_token="FIXTURE-TOKEN-EMPLOYEE-00007",
            )

            allowed = ops.invoke_tool(
                mcp_tool_name="nova_salesforce_partner_service_v1",
                arguments={"partner_account_id": default_partner, "external_case_id": case_id},
                identity=employee_identity,
                transport="rest",
                correlation_id=correlation_id,
            )

            cross_partner = ops.invoke_tool(
                mcp_tool_name="nova_salesforce_partner_service_v1",
                arguments={"partner_account_id": "SF-ACC-SYN-999", "external_case_id": case_id},
                identity=employee_identity,
                transport="rest",
                correlation_id=correlation_id,
            )

            mappings = json.loads((SF_DATA / "field_mappings.json").read_text(encoding="utf-8"))
            sensitive_excluded = "employee_email" in mappings.get("denied_inbound_fields", [])

            passed = (
                sync.status == "success"
                and allowed.status == "success"
                and cross_partner.status == "denied"
                and sensitive_excluded
            )

            return {
                "scenario_key": self.SCENARIO_KEY,
                "passed": passed,
                "correlation_id": correlation_id,
                "dynamics_system_of_record": True,
                "salesforce_sync": sync.to_dict() if hasattr(sync, "to_dict") else {"status": sync.status},
                "partner_read_allowed": allowed.to_dict(),
                "cross_partner_denied": cross_partner.to_dict(),
                "sensitive_field_policy": sensitive_excluded,
            }