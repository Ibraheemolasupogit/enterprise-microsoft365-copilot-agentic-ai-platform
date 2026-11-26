"""Deterministic synthetic enterprise dataset generator."""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from typing import Any

from enterprise import (
    DEFAULT_SEED,
    FIXED_GENERATION_TIMESTAMP,
    SCALE_PROFILE_FLAGSHIP,
    SCHEMA_VERSION,
)
from enterprise.paths import CANONICAL_DATASET, MANIFEST_FILE, SCENARIO_TRACEABILITY, SOR_MAPPING

UK_SITES = [
    ("Riverside Hospital", "London", "SITE-SYN-01"),
    ("Northside Community", "Leeds", "SITE-SYN-02"),
    ("Corporate Centre", "Birmingham", "SITE-SYN-03"),
    ("Coastal Clinic", "Brighton", "SITE-SYN-04"),
    ("Valley Outreach", "Cardiff", "SITE-SYN-05"),
]

PERSONAS = [
    ("P-ADM-01", "M365 Administrator"),
    ("P-ARC-01", "Enterprise Architect"),
    ("P-IG-01", "Information Governance Lead"),
    ("P-SEC-01", "Security Analyst"),
    ("P-NUR-01", "Ward Sister"),
    ("P-OPS-01", "Operations Manager"),
    ("P-SVC-01", "Contact Centre Agent"),
    ("P-FLD-01", "Field Coordinator"),
]


def _canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def checksum_sha256(data: dict[str, Any]) -> str:
    payload = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class Scale:
    employees: int = 48
    devices: int = 52
    knowledge_docs: int = 18
    extra_staff: int = 40


def generate_dataset(seed: int = DEFAULT_SEED, scale: Scale | None = None) -> dict[str, Any]:
    scale = scale or Scale()
    rng = random.Random(seed)

    departments = [
        {"department_id": f"DEPT-SYN-{i:02d}", "name": name, "site_id": UK_SITES[i % 5][2]}
        for i, name in enumerate(
            [
                "Digital and Data",
                "Corporate Services",
                "Acute Nursing",
                "Community Care",
                "Procurement",
                "Finance",
                "Patient Experience",
                "Clinical Governance",
            ],
            start=1,
        )
    ]

    sites = [
        {
            "site_id": sid,
            "name": f"NOVA {name} (fictional)",
            "city": city,
            "country": "GB",
            "synthetic": True,
        }
        for name, city, sid in UK_SITES
    ]

    employees: list[dict[str, Any]] = []
    entra_users: list[dict[str, Any]] = []
    persona_links: list[dict[str, Any]] = []

    for i in range(1, scale.employees + 1):
        eid = f"STAFF-SYN-{i:05d}"
        dept = departments[i % len(departments)]
        site = dept["site_id"]
        persona_id = PERSONAS[i % len(PERSONAS)][0] if i <= len(PERSONAS) else None
        employees.append(
            {
                "employee_id": eid,
                "display_name": f"Synthetic Colleague {i}",
                "department_id": dept["department_id"],
                "site_id": site,
                "persona_id": persona_id,
                "employment_status": "active" if i < scale.employees else "leavers",
                "synthetic": True,
            }
        )
        entra_users.append(
            {
                "entra_object_id_synthetic": f"entra-{eid}",
                "user_principal_name": f"synthetic{i}@novahealthcare.example",
                "employee_id": eid,
                "account_enabled": True,
                "mfa_registered": i % 3 != 0,
                "synthetic": True,
            }
        )
        if persona_id:
            persona_links.append({"employee_id": eid, "persona_id": persona_id})

    personas = [
        {"persona_id": pid, "title": title, "synthetic": True} for pid, title in PERSONAS
    ]

    groups = [
        {"group_id": "GRP-SYN-M365-ALL-STAFF", "display_name": "All Staff", "group_type": "security"},
        {"group_id": "GRP-SYN-COPILOT-PILOT", "display_name": "Copilot Pilot Cohort", "group_type": "security"},
        {"group_id": "GRP-SYN-IG-REVIEW", "display_name": "IG Reviewers", "group_type": "security"},
        {"group_id": "GRP-SYN-FIELD-ENG", "display_name": "Field Engineers", "group_type": "security"},
    ]
    memberships = [
        {"group_id": "GRP-SYN-M365-ALL-STAFF", "entra_object_id_synthetic": u["entra_object_id_synthetic"]}
        for u in entra_users[:40]
    ]
    memberships.append(
        {"group_id": "GRP-SYN-COPILOT-PILOT", "entra_object_id_synthetic": entra_users[5]["entra_object_id_synthetic"]}
    )

    licences = [
        {
            "assignment_id": f"LIC-SYN-{i:04d}",
            "entra_object_id_synthetic": u["entra_object_id_synthetic"],
            "sku": "Microsoft 365 E3" if i % 5 else "Microsoft 365 F3",
            "copilot_eligible": i % 5 != 0,
            "copilot_assigned": False,
            "synthetic": True,
        }
        for i, u in enumerate(entra_users[: scale.employees], start=1)
    ]

    devices = []
    for i in range(1, scale.devices + 1):
        employee = employees[i % len(employees)]
        compliant = i % 4 != 0
        devices.append(
            {
                "device_id": f"DEV-SYN-{i:05d}",
                "employee_id": employee["employee_id"],
                "platform": "Windows" if i % 7 else "iOS",
                "managed_by_intune": i % 6 != 0,
                "compliance_state": "compliant" if compliant else "non_compliant",
                "site_id": employee["site_id"],
                "synthetic": True,
            }
        )

    # Scenario B anchor device failure
    failed_device_id = "DEV-SYN-00007"
    devices[6]["compliance_state"] = "non_compliant"
    devices[6]["employee_id"] = employees[6]["employee_id"]

    knowledge_docs = []
    for i in range(1, scale.knowledge_docs + 1):
        sensitivity = ["public", "internal", "confidential", "highly_confidential"][(i + 1) % 4]
        knowledge_docs.append(
            {
                "document_id": f"DOC-SYN-{i:04d}",
                "title": f"Fictional Policy Document {i}",
                "library_id": "LIB-SYN-GOVERNED" if i <= 6 else "LIB-SYN-DEPT",
                "sensitivity_label": sensitivity,
                "published_version": f"v1.{i}",
                "authorised_for_copilot_grounding": i <= 6,
                "permissions": ["read"] if i <= 6 else ["read", "everyone_link"],
                "synthetic": True,
            }
        )

    sharepoint_resources = [
        {
            "resource_id": "SPO-SYN-IG-HUB",
            "url_path": "/sites/governed-knowledge",
            "resource_type": "site",
            "sensitivity_default": "internal",
            "synthetic": True,
        },
        {
            "resource_id": "LIB-SYN-GOVERNED",
            "parent_id": "SPO-SYN-IG-HUB",
            "resource_type": "library",
            "synthetic": True,
        },
    ]

    teams_workspaces = [
        {"team_id": "TEAM-SYN-OPS", "display_name": "Operations Coordination", "synthetic": True},
        {"team_id": "TEAM-SYN-IG", "display_name": "IG Working Group", "synthetic": True},
    ]

    queues = [{"queue_id": "QUEUE-SYN-DESKTOP", "name": "Digital Workplace", "sla_id": "SLA-SYN-P2"}]
    slas = [{"sla_id": "SLA-SYN-P2", "name": "Priority 2", "target_hours": 24, "synthetic": True}]

    case_b = {
        "case_id": "CASE-SYN-LAPTOP-001",
        "title": "Clinical laptop failure — ward 4B",
        "queue_id": "QUEUE-SYN-DESKTOP",
        "requester_employee_id": employees[6]["employee_id"],
        "device_id": failed_device_id,
        "status": "in_progress",
        "priority": 2,
        "opened_at": "2026-11-10T08:15:00+00:00",
        "synthetic": True,
    }
    service_cases = [case_b]

    engineers = [
        {"engineer_id": "ENG-SYN-001", "employee_id": employees[7]["employee_id"], "synthetic": True}
    ]
    work_order_b = {
        "work_order_id": "WO-SYN-00042",
        "case_id": case_b["case_id"],
        "engineer_id": engineers[0]["engineer_id"],
        "status": "scheduled",
        "site_id": "SITE-SYN-01",
        "scheduled_start": "2026-11-10T13:00:00+00:00",
        "synthetic": True,
    }
    work_orders = [work_order_b]
    maintenance_records = [
        {
            "maintenance_id": "MNT-SYN-00042",
            "work_order_id": work_order_b["work_order_id"],
            "outcome": "pending_parts",
            "synthetic": True,
        }
    ]
    escalations = [
        {
            "escalation_id": "ESC-SYN-00001",
            "case_id": case_b["case_id"],
            "reason": "parts_delay",
            "escalated_at": "2026-11-11T09:00:00+00:00",
            "synthetic": True,
        }
    ]

    warehouses = [{"warehouse_id": "WH-SYN-01", "site_id": "SITE-SYN-01", "name": "Central Stores", "synthetic": True}]
    inventory_items = [
        {"item_id": "INV-SYN-LAPTOP-14", "sku": "LAP-STD-14", "description": "Standard clinical laptop", "synthetic": True}
    ]
    stock_levels = [
        {"stock_id": "STK-SYN-0001", "warehouse_id": "WH-SYN-01", "item_id": "INV-SYN-LAPTOP-14", "quantity": 3, "synthetic": True}
    ]

    suppliers = [{"supplier_id": "SUP-SYN-001", "name": "Fictional Devices Ltd", "synthetic": True}]
    cost_centres = [{"cost_centre_id": "CC-SYN-4401", "name": "Digital Devices", "currency": "GBP", "synthetic": True}]

    req_b = {
        "requisition_id": "REQ-SYN-001",
        "case_id": case_b["case_id"],
        "item_id": "INV-SYN-LAPTOP-14",
        "quantity": 2,
        "status": "submitted",
        "cost_centre_id": "CC-SYN-4401",
        "submitted_at": "2026-11-11T10:30:00+00:00",
        "synthetic": True,
    }
    purchase_requisitions = [req_b]

    po_b = {
        "po_id": "PO-SYN-001",
        "requisition_id": req_b["requisition_id"],
        "supplier_id": "SUP-SYN-001",
        "amount_gbp": 2400.00,
        "status": "pending_approval",
        "synthetic": True,
    }
    purchase_orders = [po_b]

    approval_req = {
        "approval_id": "APR-SYN-001",
        "subject_type": "purchase_order",
        "subject_id": po_b["po_id"],
        "approver_employee_id": employees[4]["employee_id"],
        "status": "pending",
        "synthetic": True,
    }
    approval_requests = [approval_req]
    approval_decisions: list[dict[str, Any]] = []

    supplier_invoices: list[dict[str, Any]] = []

    onboarding_req = {
        "request_id": "AAR-SYN-ONBOARD-001",
        "employee_id": employees[-1]["employee_id"],
        "applications": ["Microsoft 365", "Teams", "SharePoint"],
        "status": "fulfilled",
        "synthetic": True,
    }

    sf_accounts = [
        {"sf_account_id": "SF-ACC-SYN-001", "name": "Fictional Partner HealthTech", "synthetic": True}
    ]
    sf_contacts = [
        {
            "sf_contact_id": "SF-CON-SYN-001",
            "sf_account_id": "SF-ACC-SYN-001",
            "name": "Alex Synthetic",
            "synthetic": True,
        }
    ]
    partners = [
        {"partner_id": "PARTNER-SYN-001", "name": "Fictional Partner HealthTech", "synthetic": True}
    ]
    xmap = [
        {
            "mapping_id": "MAP-SYN-001",
            "salesforce_account_id": "SF-ACC-SYN-001",
            "dynamics_partner_id": "PARTNER-SYN-001",
            "sync_status": "synthetic_csv_pattern",
            "synthetic": True,
        }
    ]

    partner_case = {
        "case_id": "CASE-SYN-PARTNER-001",
        "title": "Partner onboarding query",
        "queue_id": "QUEUE-SYN-DESKTOP",
        "requester_employee_id": employees[10]["employee_id"],
        "partner_id": "PARTNER-SYN-001",
        "status": "active",
        "opened_at": "2026-11-12T11:00:00+00:00",
        "synthetic": True,
    }
    service_cases.append(partner_case)

    agents = [
        {
            "agent_id": "AGENT-SYN-KNOWLEDGE",
            "name": "Policy Knowledge Assistant (planned)",
            "owner_persona_id": "P-IG-01",
            "technical_owner_persona_id": "P-ARC-01",
            "status": "design_only",
            "synthetic": True,
        },
        {
            "agent_id": "AGENT-SYN-OPS",
            "name": "Operations Concierge (planned)",
            "owner_persona_id": "P-OPS-01",
            "technical_owner_persona_id": "P-ADM-01",
            "status": "design_only",
            "synthetic": True,
        },
    ]

    execution_f = {
        "execution_id": "EXEC-SYN-00001",
        "agent_id": "AGENT-SYN-OPS",
        "correlation_id": "CORR-SYN-00001",
        "status": "awaiting_human_approval",
        "initiated_at": "2026-11-13T14:00:00+00:00",
        "synthetic": True,
    }
    tool_inv = {
        "invocation_id": "TOOL-SYN-00001",
        "execution_id": execution_f["execution_id"],
        "tool_name": "graph_read_service_case",
        "mutating": False,
        "synthetic": True,
    }
    audit_events = [
        {
            "audit_id": "AUDIT-SYN-00001",
            "correlation_id": execution_f["correlation_id"],
            "event_type": "agent_tool_invocation",
            "actor_persona_id": "P-OPS-01",
            "occurred_at": "2026-11-13T14:00:01+00:00",
            "synthetic": True,
        }
    ]

    incident_case = {
        "case_id": "INC-SYN-00077",
        "title": "Suspicious sign-in pattern (synthetic)",
        "status": "investigating",
        "opened_at": "2026-11-14T06:22:00+00:00",
        "assigned_persona_id": "P-SEC-01",
        "synthetic": True,
    }

    exec_report = {
        "report_pack_id": "RPT-SYN-EXEC-001",
        "title": "Weekly operational summary",
        "owner_persona_id": "P-OPS-01",
        "synthetic": True,
    }

    scenario_fixtures = {
        "SCEN-A-onboarding": {
            "process_id": "PROC-ONBOARD",
            "entity_refs": [
                employees[-1]["employee_id"],
                onboarding_req["request_id"],
                entra_users[-1]["entra_object_id_synthetic"],
                licences[-1]["assignment_id"],
            ],
            "case_type": "normal",
        },
        "SCEN-B-laptop-lifecycle": {
            "process_id": "PROC-LAPTOP",
            "entity_refs": [
                case_b["case_id"],
                failed_device_id,
                work_order_b["work_order_id"],
                req_b["requisition_id"],
                po_b["po_id"],
                approval_req["approval_id"],
                "INV-SYN-LAPTOP-14",
            ],
            "case_type": "normal",
            "exception_refs": ["ESC-SYN-00001"],
        },
        "SCEN-C-policy-assistance": {
            "process_id": "PROC-POLICY",
            "entity_refs": [knowledge_docs[0]["document_id"], knowledge_docs[5]["document_id"]],
            "unauthorized_doc_ref": knowledge_docs[10]["document_id"],
            "case_type": "permission_aware",
        },
        "SCEN-D-executive-productivity": {
            "process_id": "PROC-EXEC",
            "entity_refs": [exec_report["report_pack_id"], employees[4]["employee_id"]],
            "case_type": "normal",
        },
        "SCEN-E-security-incident": {
            "process_id": "PROC-SECINC",
            "entity_refs": [incident_case["case_id"], audit_events[0]["audit_id"]],
            "case_type": "normal",
        },
        "SCEN-F-multi-agent-operations": {
            "process_id": "PROC-SECINC",
            "note": "Governed multi-agent operations fixture",
            "entity_refs": [
                execution_f["execution_id"],
                tool_inv["invocation_id"],
                agents[1]["agent_id"],
                audit_events[0]["audit_id"],
            ],
            "case_type": "governed",
        },
        "SCEN-G-partner-coordination": {
            "process_id": "PROC-PARTNER",
            "entity_refs": [
                partner_case["case_id"],
                xmap[0]["mapping_id"],
                sf_accounts[0]["sf_account_id"],
                partners[0]["partner_id"],
            ],
            "case_type": "normal",
        },
    }

    sor_index = json.loads(SOR_MAPPING.read_text(encoding="utf-8"))

    dataset = {
        "metadata": {
            "schema_version": SCHEMA_VERSION,
            "synthetic": True,
            "disclaimer": "Fictional NOVA Healthcare enterprise dataset. Not a Microsoft or Salesforce export.",
            "generator_seed": seed,
            "scale_profile": SCALE_PROFILE_FLAGSHIP,
            "generated_at": FIXED_GENERATION_TIMESTAMP,
        },
        "organisation": {
            "sites": sites,
            "departments": departments,
            "employees": employees,
            "personas": personas,
            "persona_assignments": persona_links,
        },
        "identity": {
            "entra_users": entra_users,
            "entra_groups": groups,
            "group_memberships": memberships,
            "licence_assignments": licences,
        },
        "digital_workplace": {
            "devices": devices,
            "equipment_assets": [
                {"asset_id": "ASSET-SYN-001", "device_id": failed_device_id, "synthetic": True}
            ],
            "application_access_requests": [onboarding_req],
            "teams_workspaces": teams_workspaces,
            "sharepoint_resources": sharepoint_resources,
            "knowledge_documents": knowledge_docs,
        },
        "service_operations": {
            "service_queues": queues,
            "sla_definitions": slas,
            "service_cases": service_cases,
            "work_orders": work_orders,
            "field_engineers": engineers,
            "maintenance_records": maintenance_records,
            "case_escalations": escalations,
            "security_incidents": [incident_case],
            "executive_reporting": [exec_report],
        },
        "supply_chain_finance": {
            "warehouses": warehouses,
            "inventory_items": inventory_items,
            "stock_levels": stock_levels,
            "suppliers": suppliers,
            "cost_centres": cost_centres,
            "purchase_requisitions": purchase_requisitions,
            "purchase_orders": purchase_orders,
            "supplier_invoices": supplier_invoices,
            "approval_requests": approval_requests,
            "approval_decisions": approval_decisions,
        },
        "external_integration": {
            "salesforce_accounts": sf_accounts,
            "salesforce_contacts": sf_contacts,
            "partner_organisations": partners,
            "cross_platform_mappings": xmap,
        },
        "agent_governance": {
            "agent_definitions": agents,
            "agent_executions": [execution_f],
            "agent_tool_invocations": [tool_inv],
            "audit_events": audit_events,
        },
        "scenario_fixtures": scenario_fixtures,
        "system_of_record_index": sor_index,
    }

    if len(memberships) > 20:
        rng.shuffle(memberships[10:20])
    return dataset


def build_manifest(dataset: dict[str, Any]) -> dict[str, Any]:
    counts: dict[str, int] = {}

    def walk(obj: Any, prefix: str = "") -> None:
        if isinstance(obj, list) and obj and isinstance(obj[0], dict) and "synthetic" in obj[0]:
            counts[prefix or "records"] = len(obj)
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, k if not prefix else f"{prefix}.{k}")

    for section, content in dataset.items():
        if section in ("metadata", "scenario_fixtures", "system_of_record_index"):
            continue
        if isinstance(content, dict):
            for key, val in content.items():
                if isinstance(val, list):
                    counts[key] = len(val)

    body_for_hash = {k: v for k, v in dataset.items() if k != "metadata"}
    return {
        "schema_version": SCHEMA_VERSION,
        "synthetic": True,
        "generator_seed": dataset["metadata"]["generator_seed"],
        "scale_profile": dataset["metadata"]["scale_profile"],
        "generated_at": dataset["metadata"]["generated_at"],
        "record_counts": dict(sorted(counts.items())),
        "checksum_sha256": checksum_sha256(body_for_hash),
        "scenario_keys": sorted(dataset["scenario_fixtures"].keys()),
    }


def write_outputs(seed: int = DEFAULT_SEED) -> dict[str, Any]:
    from enterprise.paths import CANONICAL_DATASET, MANIFEST_FILE, SCENARIO_TRACEABILITY

    dataset = generate_dataset(seed=seed)
    manifest = build_manifest(dataset)
    OUTPUT_DIR = CANONICAL_DATASET.parent
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CANONICAL_DATASET.write_text(_canonical_json(dataset), encoding="utf-8")
    MANIFEST_FILE.write_text(_canonical_json(manifest), encoding="utf-8")
    trace = {
        "schema_version": SCHEMA_VERSION,
        "synthetic": True,
        "scenarios": [
            {
                "scenario_key": key,
                "process_id": val.get("process_id"),
                "entity_refs": val.get("entity_refs", []),
                "case_type": val.get("case_type"),
            }
            for key, val in sorted(dataset["scenario_fixtures"].items())
        ],
    }
    SCENARIO_TRACEABILITY.write_text(_canonical_json(trace), encoding="utf-8")
    return {"dataset": dataset, "manifest": manifest}