"""Automated tests for the Milestone 2 assessment engine."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from assessment.engine.report import build_report, canonical_json, write_report
from assessment.engine.scoring import calculate_maturity, classify_gaps, identify_blockers
from assessment.engine.validate import ValidationError, load_json, validate_assessment_bundle
from assessment.engine.paths import BASELINE_FILE, MATURITY_FILES


def _bundle():
    return validate_assessment_bundle()


class InvalidRecordTests(unittest.TestCase):
    def test_rejects_non_synthetic_record(self):
        bundle = _bundle()
        bad = copy.deepcopy(bundle["baseline"])
        bad["synthetic"] = False
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(baseline_doc=bad)
        self.assertTrue(any("synthetic must be true" in err for err in ctx.exception.errors))

    def test_rejects_control_score_out_of_range(self):
        bundle = _bundle()
        controls = copy.deepcopy(bundle["controls"])
        controls["controls"][0]["score"] = 9
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(controls_doc=controls)
        self.assertTrue(any("score must be integer 0-5" in err for err in ctx.exception.errors))


class DuplicateIdentifierTests(unittest.TestCase):
    def test_rejects_duplicate_control_ids(self):
        bundle = _bundle()
        controls = copy.deepcopy(bundle["controls"])
        controls["controls"][1]["id"] = controls["controls"][0]["id"]
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(controls_doc=controls)
        self.assertTrue(any("duplicate control id" in err for err in ctx.exception.errors))

    def test_rejects_duplicate_gap_ids(self):
        bundle = _bundle()
        gaps = copy.deepcopy(bundle["gaps"])
        gaps["gaps"][1]["id"] = gaps["gaps"][0]["id"]
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(gaps_doc=gaps)
        self.assertTrue(any("duplicate gap id" in err for err in ctx.exception.errors))


class MissingEvidenceTests(unittest.TestCase):
    def test_null_score_with_assumed_evidence_is_rejected(self):
        bundle = _bundle()
        controls = copy.deepcopy(bundle["controls"])
        controls["controls"][0]["score"] = None
        controls["controls"][0]["evidence_state"] = "assumed_synthetic"
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(controls_doc=controls)
        self.assertTrue(any("missing assessment evidence" in err for err in ctx.exception.errors))

    def test_unassessed_controls_are_not_scored_as_compliant(self):
        bundle = _bundle()
        result = calculate_maturity(bundle["dimensions"], bundle["controls"])
        self.assertIn("CTL-IAM-05", result["unknown_or_unassessed_control_ids"])
        iam = next(d for d in result["dimensions"] if d["id"] == "DIM-IAM")
        self.assertEqual(iam["assessed_controls"], 4)
        self.assertEqual(iam["total_controls"], 5)
        self.assertLess(iam["coverage"], 1.0)
        self.assertNotEqual(iam["score"], 5)


class MaturityScoreTests(unittest.TestCase):
    def test_known_dimension_and_overall_scores(self):
        bundle = _bundle()
        result = calculate_maturity(bundle["dimensions"], bundle["controls"])
        scores = {d["id"]: d["score"] for d in result["dimensions"]}
        self.assertEqual(scores["DIM-TENANT-ADMIN"], 1.0)
        self.assertEqual(scores["DIM-IAM"], 1.25)
        self.assertEqual(scores["DIM-ZT"], 1.75)
        self.assertEqual(scores["DIM-ENDPOINT"], 1.75)
        self.assertEqual(scores["DIM-COLLAB"], 1.5)
        self.assertEqual(scores["DIM-INFO-PROT"], 0.75)
        self.assertEqual(scores["DIM-SECOPS"], 1.0)
        self.assertEqual(scores["DIM-BIZAPPS"], 1.0)
        self.assertEqual(scores["DIM-AUTO"], 1.33)
        self.assertEqual(scores["DIM-COPILOT"], 1.0)
        self.assertEqual(scores["DIM-AGENT-GOV"], 0.0)
        self.assertEqual(scores["DIM-ADOPTION"], 1.5)
        self.assertEqual(result["overall_maturity_score"], 1.15)

    def test_null_scores_excluded_from_mean(self):
        dimensions = load_json(MATURITY_FILES["dimensions"])
        controls = {
            "controls": [
                {
                    "id": "CTL-X-01",
                    "dimension_id": "DIM-TENANT-ADMIN",
                    "score": 4,
                    "evidence_state": "assumed_synthetic",
                },
                {
                    "id": "CTL-X-02",
                    "dimension_id": "DIM-TENANT-ADMIN",
                    "score": None,
                    "evidence_state": "unassessed",
                },
            ]
        }
        # Only one dimension has controls; others score None and are excluded from overall.
        result = calculate_maturity(dimensions, controls)
        tenant = next(d for d in result["dimensions"] if d["id"] == "DIM-TENANT-ADMIN")
        self.assertEqual(tenant["score"], 4.0)
        self.assertEqual(result["overall_maturity_score"], 4.0)


class SeverityAndGateTests(unittest.TestCase):
    def test_severity_classification_is_stable(self):
        bundle = _bundle()
        classified = classify_gaps(bundle["gaps"])
        severities = [g["severity"] for g in classified["gaps_prioritised"]]
        self.assertEqual(severities, sorted(severities, key=lambda s: {"critical": 0, "high": 1, "medium": 2, "low": 3}[s]))
        self.assertGreaterEqual(classified["counts_by_severity"]["critical"], 1)
        self.assertEqual(classified["gaps_prioritised"][0]["severity"], "critical")

    def test_readiness_gate_fails_on_synthetic_estate(self):
        bundle = _bundle()
        blockers = identify_blockers(bundle["gaps"], bundle["controls"])
        self.assertFalse(blockers["readiness_gate_passed"])
        self.assertGreater(blockers["blocker_count"], 0)
        self.assertTrue(any(b["id"] == "GAP-01" for b in blockers["gap_blockers"]))

    def test_readiness_gate_passes_when_blockers_cleared(self):
        bundle = _bundle()
        gaps = copy.deepcopy(bundle["gaps"])
        controls = copy.deepcopy(bundle["controls"])
        for gap in gaps["gaps"]:
            gap["deployment_blocker"] = False
        for control in controls["controls"]:
            if control.get("critical_for_copilot"):
                control["score"] = 3
                control["evidence_state"] = "assumed_synthetic"
                control["compliance_state"] = "partial"
        blockers = identify_blockers(gaps, controls)
        self.assertTrue(blockers["readiness_gate_passed"])
        self.assertEqual(blockers["blocker_count"], 0)


class DeterministicOutputTests(unittest.TestCase):
    def test_two_runs_produce_identical_json(self):
        first = canonical_json(build_report())
        second = canonical_json(build_report())
        self.assertEqual(first, second)
        parsed = json.loads(first)
        self.assertEqual(parsed["report_id"], "NOVA-M2-CURRENT-STATE-REPORT")
        self.assertTrue(parsed["synthetic"])
        self.assertFalse(parsed["copilot_readiness"]["readiness_gate_passed"])

    def test_written_report_matches_canonical_form(self):
        path = Path("assessment/output/current_state_assessment.json")
        write_report(path)
        on_disk = path.read_text(encoding="utf-8")
        self.assertEqual(on_disk, canonical_json(build_report()))


class BaselineMetricTests(unittest.TestCase):
    def test_rejects_missing_baseline_value(self):
        bundle = _bundle()
        baseline = copy.deepcopy(bundle["baseline"])
        del baseline["metrics"][0]["synthetic_baseline_value"]
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(baseline_doc=baseline)
        self.assertTrue(any("synthetic_baseline_value" in err for err in ctx.exception.errors))

    def test_rejects_non_numeric_baseline(self):
        bundle = _bundle()
        baseline = copy.deepcopy(bundle["baseline"])
        baseline["metrics"][0]["synthetic_baseline_value"] = "twelve days"
        with self.assertRaises(ValidationError) as ctx:
            validate_assessment_bundle(baseline_doc=baseline)
        self.assertTrue(any("must be numeric" in err for err in ctx.exception.errors))

    def test_canonical_baseline_file_is_synthetic(self):
        doc = load_json(BASELINE_FILE)
        self.assertTrue(doc["synthetic"])
        self.assertIsNone(doc["roai_method"]["claimed_realised_roai"])
        self.assertGreaterEqual(len(doc["metrics"]), 9)


if __name__ == "__main__":
    unittest.main()
