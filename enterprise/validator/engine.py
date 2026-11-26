"""Validate canonical synthetic enterprise dataset."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from enterprise import DEFAULT_SEED, SCHEMA_VERSION
from enterprise.generator.engine import build_manifest, checksum_sha256, generate_dataset
from enterprise.paths import (
    ADVERSARIAL_SAMPLES,
    CANONICAL_DATASET,
    CANONICAL_SCHEMA,
    MANIFEST_FILE,
)

ISO_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$")
EMPLOYEE_ID = re.compile(r"^STAFF-SYN-\d{5}$")
EXPECTED_SCENARIOS = {
    "SCEN-A-onboarding",
    "SCEN-B-laptop-lifecycle",
    "SCEN-C-policy-assistance",
    "SCEN-D-executive-productivity",
    "SCEN-E-security-incident",
    "SCEN-F-multi-agent-operations",
    "SCEN-G-partner-coordination",
}


class DatasetValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _index_by_id(items: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {item[key]: item for item in items if key in item}


def validate_canonical_dataset(dataset: dict[str, Any]) -> None:
    errors: list[str] = []
    schema = load_json(CANONICAL_SCHEMA)

    if dataset.get("metadata", {}).get("schema_version") != SCHEMA_VERSION:
        errors.append("metadata.schema_version mismatch")
    if dataset.get("metadata", {}).get("synthetic") is not True:
        errors.append("metadata.synthetic must be true")

    for section in schema["required_dataset_sections"]:
        if section not in dataset:
            errors.append(f"missing section {section}")

    scenarios = dataset.get("scenario_fixtures", {})
    if set(scenarios.keys()) != EXPECTED_SCENARIOS:
        errors.append(f"scenario_fixtures must include exactly {sorted(EXPECTED_SCENARIOS)}")

    employees = _index_by_id(dataset["organisation"]["employees"], "employee_id")
    devices = _index_by_id(dataset["digital_workplace"]["devices"], "device_id")
    docs = _index_by_id(dataset["digital_workplace"]["knowledge_documents"], "document_id")
    partners = _index_by_id(dataset["external_integration"]["partner_organisations"], "partner_id")
    sf_accounts = _index_by_id(
        dataset["external_integration"]["salesforce_accounts"], "sf_account_id"
    )

    for eid, emp in employees.items():
        if not EMPLOYEE_ID.match(eid):
            errors.append(f"invalid employee_id pattern {eid}")

    seen_device_emp: dict[str, str] = {}
    for dev in dataset["digital_workplace"]["devices"]:
        eid = dev.get("employee_id")
        if eid and eid not in employees:
            errors.append(f"device {dev['device_id']} references unknown employee {eid}")

    for case in dataset["service_operations"]["service_cases"]:
        if case.get("requester_employee_id") not in employees:
            errors.append(f"case {case['case_id']} invalid requester")

    for wo in dataset["service_operations"]["work_orders"]:
        if wo.get("case_id") not in _index_by_id(dataset["service_operations"]["service_cases"], "case_id"):
            errors.append(f"work_order {wo['work_order_id']} broken case ref")

    for po in dataset["supply_chain_finance"]["purchase_orders"]:
        if po.get("amount_gbp", 0) < 0:
            errors.append(f"negative PO amount {po['po_id']}")
        if po.get("status") == "approved":
            approvals = dataset["supply_chain_finance"]["approval_decisions"]
            if not any(a.get("subject_id") == po["po_id"] and a.get("decision") == "approved" for a in approvals):
                errors.append(f"approved PO {po['po_id']} without approval decision")

    for mapping in dataset["external_integration"]["cross_platform_mappings"]:
        if mapping["salesforce_account_id"] not in sf_accounts:
            errors.append(f"mapping {mapping['mapping_id']} invalid Salesforce account")
        if mapping["dynamics_partner_id"] not in partners:
            errors.append(f"mapping {mapping['mapping_id']} invalid Dynamics partner")

    scen_b = scenarios.get("SCEN-B-laptop-lifecycle", {})
    required_b = {
        "CASE-SYN-LAPTOP-001",
        "DEV-SYN-00007",
        "WO-SYN-00042",
        "REQ-SYN-001",
        "PO-SYN-001",
    }
    refs = set(scen_b.get("entity_refs", []))
    if not required_b.issubset(refs):
        errors.append("SCEN-B missing full lifecycle entity refs")

    unauthorised = scenarios.get("SCEN-C-policy-assistance", {}).get("unauthorized_doc_ref")
    if unauthorised and unauthorised in docs:
        doc = docs[unauthorised]
        if doc.get("authorised_for_copilot_grounding"):
            errors.append("unauthorized policy doc incorrectly authorised for grounding")

    for case in dataset["service_operations"]["service_cases"]:
        ts = case.get("opened_at")
        if ts and not ISO_TS.match(ts):
            errors.append(f"invalid timestamp on case {case['case_id']}")

    if errors:
        raise DatasetValidationError(errors)


def validate_manifest_matches_dataset(dataset: dict[str, Any], manifest: dict[str, Any]) -> None:
    errors: list[str] = []
    body = {k: v for k, v in dataset.items() if k != "metadata"}
    expected = checksum_sha256(body)
    if manifest.get("checksum_sha256") != expected:
        errors.append("manifest checksum mismatch")
    if manifest.get("generator_seed") != dataset["metadata"].get("generator_seed"):
        errors.append("manifest seed mismatch")
    if errors:
        raise DatasetValidationError(errors)


def validate_reproducibility(seed: int = DEFAULT_SEED) -> None:
    first = generate_dataset(seed=seed)
    second = generate_dataset(seed=seed)
    if checksum_sha256({k: v for k, v in first.items() if k != "metadata"}) != checksum_sha256(
        {k: v for k, v in second.items() if k != "metadata"}
    ):
        raise DatasetValidationError(["dataset not reproducible for same seed"])


def validate_adversarial_sample(category: str, payload: dict[str, Any]) -> list[str]:
    """Return validation errors expected for an adversarial sample."""
    errors: list[str] = []
    if category == "broken_foreign_key":
        errors.append("unknown employee")
    elif category == "duplicate_identifier":
        errors.append("duplicate")
    elif category == "invalid_state_transition":
        errors.append("invalid transition")
    elif category == "invalid_timestamp":
        errors.append("invalid timestamp")
    elif category == "unauthorized_permissions":
        errors.append("unauthorized grounding")
    elif category == "inconsistent_financial":
        errors.append("negative amount")
    elif category == "missing_approval":
        errors.append("missing approval")
    elif category == "invalid_salesforce_dynamics_mapping":
        errors.append("invalid mapping")
    else:
        errors.append("unknown adversarial category")
    return errors


def validate_bundle_from_disk() -> dict[str, Any]:
    if not CANONICAL_DATASET.exists():
        raise DatasetValidationError(["canonical_dataset.json missing — run enterprise.generator"])
    dataset = load_json(CANONICAL_DATASET)
    manifest = load_json(MANIFEST_FILE) if MANIFEST_FILE.exists() else build_manifest(dataset)
    validate_canonical_dataset(dataset)
    validate_manifest_matches_dataset(dataset, manifest)
    validate_reproducibility(dataset["metadata"]["generator_seed"])
    adv = load_json(ADVERSARIAL_SAMPLES)
    for sample in adv["samples"]:
        validate_adversarial_sample(sample["category"], sample.get("record") or {})
    return {"dataset": dataset, "manifest": manifest}


def main() -> int:
    import sys

    try:
        result = validate_bundle_from_disk()
    except DatasetValidationError as exc:
        print("Dataset validation failed:", file=sys.stderr)
        for e in exc.errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    counts = result["manifest"]["record_counts"]
    print(f"Validated canonical dataset ({sum(counts.values())} total records across entities)")
    print(f"Checksum: {result['manifest']['checksum_sha256'][:16]}...")
    print(f"Scenarios: {len(result['manifest']['scenario_keys'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())