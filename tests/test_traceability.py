"""Tests for M3 architecture traceability validation."""

from __future__ import annotations

import copy
import unittest

from assessment.engine.traceability import (
    EXPECTED_COPILOT_BLOCKER_COUNT,
    TraceabilityError,
    build_traceability_report,
    compute_blocker_remediation_paths,
    validate_m3_bundle,
)


class TraceabilityPositiveTests(unittest.TestCase):
    def test_canonical_bundle_validates(self):
        bundle = validate_m3_bundle()
        self.assertIn("remediation", bundle)
        report = build_traceability_report(bundle)
        self.assertFalse(report["remaining_blockers"]["copilot_gate_passed"])
        self.assertEqual(report["m2_baseline"]["overall_maturity_score"], 1.15)
        self.assertTrue(report["remediation_all_planned"])

    def test_seven_flagship_scenarios_mapped(self):
        bundle = validate_m3_bundle()
        self.assertEqual(len(bundle["adoption"]["flagship_scenario_map"]), 7)

    def test_all_26_copilot_blockers_have_remediation_paths(self):
        bundle = validate_m3_bundle()
        paths = bundle["blocker_remediation_paths"]
        self.assertEqual(len(paths), EXPECTED_COPILOT_BLOCKER_COUNT)
        self.assertTrue(all(p["remediation_ids"] for p in paths))
        report = build_traceability_report(bundle)
        cov = report["blocker_remediation_coverage"]
        self.assertEqual(cov["expected_blocker_count"], 26)
        self.assertEqual(cov["mapped_blocker_count"], 26)
        self.assertFalse(report["m2_baseline"]["readiness_gate_passed"])

    def test_blocker_paths_match_explicit_addresses_field(self):
        bundle = validate_m3_bundle()
        computed = compute_blocker_remediation_paths(
            bundle["m2_report"], bundle["remediation"]["items"]
        )
        self.assertEqual(len(computed), 26)
        ctl_so04 = next(p for p in computed if p["blocker_id"] == "CTL-SO-04")
        self.assertIn("REM-GAP-13", ctl_so04["remediation_ids"])


class BlockerPathTests(unittest.TestCase):
    def test_non_blocker_in_addresses_m2_blocker_ids_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"][0]["addresses_m2_blocker_ids"] = ["GAP-99"]
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(
            any("non-blocker" in e or "GAP-99" in e for e in ctx.exception.errors)
        )


class UnmappedGapTests(unittest.TestCase):
    def test_missing_gap_mapping_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"] = [
            item for item in remediation["items"] if item.get("id") != "REM-GAP-13"
        ]
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("unmapped M2 gap" in e for e in ctx.exception.errors))


class MilestoneReferenceTests(unittest.TestCase):
    def test_invalid_milestone_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"][0]["implementation_milestone"] = "M99"
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("invalid implementation_milestone" in e for e in ctx.exception.errors))


class OwnershipTests(unittest.TestCase):
    def test_missing_owner_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"][0]["accountable_owner"] = ""
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("accountable_owner" in e for e in ctx.exception.errors))


class DependencyCycleTests(unittest.TestCase):
    def test_dependency_cycle_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        a = next(i for i in remediation["items"] if i["id"] == "REM-GAP-06")
        b = next(i for i in remediation["items"] if i["id"] == "REM-GAP-07")
        a["dependencies"] = ["REM-GAP-07"]
        b["dependencies"] = ["REM-GAP-06"]
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("cycle" in e.lower() for e in ctx.exception.errors))


class PrematureCopilotTests(unittest.TestCase):
    def test_premature_copilot_wave_fails(self):
        bundle = validate_m3_bundle()
        adoption = copy.deepcopy(bundle["adoption"])
        wave = next(w for w in adoption["waves"] if w["id"] == "WAVE-2")
        wave["entry_criteria"] = ["training scheduled only"]
        wave["required_remediation_ids"] = []
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(adoption_doc=adoption)
        self.assertTrue(any("premature Copilot" in e for e in ctx.exception.errors))


class AcceptanceEvidenceTests(unittest.TestCase):
    def test_missing_acceptance_criteria_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"][0]["acceptance_criteria"] = []
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("acceptance_criteria" in e for e in ctx.exception.errors))

    def test_fabricated_remediation_closure_fails(self):
        bundle = validate_m3_bundle()
        remediation = copy.deepcopy(bundle["remediation"])
        remediation["items"][0]["remediated"] = True
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(remediation_doc=remediation)
        self.assertTrue(any("remediated=true" in e for e in ctx.exception.errors))


class ComponentStatusTests(unittest.TestCase):
    def test_missing_component_status_fails(self):
        bundle = validate_m3_bundle()
        components = copy.deepcopy(bundle["components"])
        components["components"][0]["implementation_status"] = "shipped"
        with self.assertRaises(TraceabilityError) as ctx:
            validate_m3_bundle(components_doc=components)
        self.assertTrue(any("implementation_status" in e for e in ctx.exception.errors))


if __name__ == "__main__":
    unittest.main()