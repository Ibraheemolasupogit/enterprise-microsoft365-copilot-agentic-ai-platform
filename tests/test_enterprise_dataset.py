"""Tests for Milestone 4 synthetic enterprise dataset."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from enterprise import DEFAULT_SEED
from enterprise.generator.engine import build_manifest, checksum_sha256, generate_dataset, write_outputs
from enterprise.validator.engine import (
    DatasetValidationError,
    validate_adversarial_sample,
    validate_canonical_dataset,
    validate_manifest_matches_dataset,
    validate_reproducibility,
)

REPO = Path(__file__).resolve().parents[1]


class DeterministicGenerationTests(unittest.TestCase):
    def test_same_seed_produces_same_checksum(self):
        a = generate_dataset(DEFAULT_SEED)
        b = generate_dataset(DEFAULT_SEED)
        ca = checksum_sha256({k: v for k, v in a.items() if k != "metadata"})
        cb = checksum_sha256({k: v for k, v in b.items() if k != "metadata"})
        self.assertEqual(ca, cb)

    def test_manifest_matches_dataset(self):
        dataset = generate_dataset()
        manifest = build_manifest(dataset)
        validate_manifest_matches_dataset(dataset, manifest)


class ScenarioCompletenessTests(unittest.TestCase):
    def test_seven_flagship_scenarios_present(self):
        dataset = generate_dataset()
        self.assertEqual(len(dataset["scenario_fixtures"]), 7)
        scen_b = dataset["scenario_fixtures"]["SCEN-B-laptop-lifecycle"]
        self.assertIn("CASE-SYN-LAPTOP-001", scen_b["entity_refs"])
        self.assertIn("PO-SYN-001", scen_b["entity_refs"])


class PositiveValidationTests(unittest.TestCase):
    def test_canonical_dataset_validates(self):
        dataset = generate_dataset()
        validate_canonical_dataset(dataset)

    def test_write_outputs_roundtrip(self):
        write_outputs()
        data = json.loads((REPO / "enterprise/output/canonical_dataset.json").read_text())
        manifest = json.loads((REPO / "enterprise/output/manifest.json").read_text())
        validate_canonical_dataset(data)
        validate_manifest_matches_dataset(data, manifest)


class BrokenForeignKeyTests(unittest.TestCase):
    def test_unknown_employee_on_case_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        bad["service_operations"]["service_cases"].append(
            {
                "case_id": "CASE-SYN-TEST",
                "requester_employee_id": "STAFF-SYN-99999",
                "opened_at": "2026-11-01T00:00:00+00:00",
                "synthetic": True,
            }
        )
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class InvalidTransitionTests(unittest.TestCase):
    def test_approved_po_without_decision_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        bad["supply_chain_finance"]["purchase_orders"][0]["status"] = "approved"
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class TimestampTests(unittest.TestCase):
    def test_bad_timestamp_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        bad["service_operations"]["service_cases"][0]["opened_at"] = "yesterday"
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class PermissionTests(unittest.TestCase):
    def test_unauthorised_grounding_doc_fails_when_marked_grounded(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        doc_id = bad["scenario_fixtures"]["SCEN-C-policy-assistance"]["unauthorized_doc_ref"]
        for doc in bad["digital_workplace"]["knowledge_documents"]:
            if doc["document_id"] == doc_id:
                doc["authorised_for_copilot_grounding"] = True
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class FinancialTests(unittest.TestCase):
    def test_negative_po_amount_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        bad["supply_chain_finance"]["purchase_orders"][0]["amount_gbp"] = -1
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class MappingTests(unittest.TestCase):
    def test_invalid_partner_mapping_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        bad["external_integration"]["cross_platform_mappings"][0]["dynamics_partner_id"] = "PARTNER-MISSING"
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


class AdversarialIsolationTests(unittest.TestCase):
    def test_adversarial_categories_produce_errors(self):
        adv = json.loads((REPO / "enterprise/adversarial/invalid_records.json").read_text())
        for sample in adv["samples"]:
            errs = validate_adversarial_sample(sample["category"], sample.get("record") or {})
            self.assertTrue(errs)


class ReproducibilityTests(unittest.TestCase):
    def test_reproducibility_helper(self):
        validate_reproducibility(DEFAULT_SEED)


class IncompleteScenarioTests(unittest.TestCase):
    def test_missing_scenario_key_fails(self):
        dataset = generate_dataset()
        bad = copy.deepcopy(dataset)
        del bad["scenario_fixtures"]["SCEN-G-partner-coordination"]
        with self.assertRaises(DatasetValidationError):
            validate_canonical_dataset(bad)


if __name__ == "__main__":
    unittest.main()