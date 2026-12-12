"""Temporal determinism for Intune scenario evidence freshness (M27A.6)."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from dynamics365.scenario_b import DynamicsScenarioB
from dynamics365.store.database import DynamicsDatabase
from intune.inventory.catalogue import STALE_EVIDENCE_DAYS, DeviceInventoryCatalogue
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.scenarios.scenario_b import ClinicalLaptopFailureScenario, SCENARIO_B_DEVICE
from intune.simulation.clock import (
    DEFAULT_SCENARIO_EVALUATION_UTC,
    remediation_evidence_timestamp,
    scenario_evaluation_utc_iso,
)
from intune.simulation.state import DeviceSimulationState
from power_platform.store.database import WorkflowDatabase
from salesforce.scenario_b import SalesforceScenarioB


class IntuneTemporalDeterminismTests(unittest.TestCase):
    def test_freshness_threshold_is_fourteen_days(self) -> None:
        self.assertEqual(STALE_EVIDENCE_DAYS, 14)

    def test_scenario_anchor_evidence_stale_at_evaluation(self) -> None:
        cat = DeviceInventoryCatalogue()
        self.assertTrue(
            cat.compliance_evidence_stale(
                SCENARIO_B_DEVICE,
                now_utc=scenario_evaluation_utc_iso(),
            )
        )

    def test_remediation_evidence_fresh_at_scenario_evaluation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            wf.simulate_remediation(SCENARIO_B_DEVICE)
            self.assertFalse(
                wf.catalogue.compliance_evidence_stale(
                    SCENARIO_B_DEVICE,
                    now_utc=scenario_evaluation_utc_iso(),
                )
            )

    def _scenario_b_passes(self) -> bool:
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            return ClinicalLaptopFailureScenario(workflow=wf).run().passed

    def test_scenario_b_stable_on_december_five_twenty_twenty_six(self) -> None:
        with mock.patch(
            "intune.simulation.clock.operational_utc_now_iso",
            return_value="2026-12-05T06:00:00Z",
        ):
            self.assertTrue(self._scenario_b_passes())

    def test_scenario_b_stable_on_december_twelve_twenty_twenty_six(self) -> None:
        with mock.patch(
            "intune.simulation.clock.operational_utc_now_iso",
            return_value="2026-12-12T03:30:00Z",
        ):
            self.assertTrue(self._scenario_b_passes())

    def test_scenario_b_stable_thirty_days_after_anchor(self) -> None:
        with mock.patch(
            "intune.simulation.clock.operational_utc_now_iso",
            return_value="2026-12-27T12:00:00Z",
        ):
            self.assertTrue(self._scenario_b_passes())

    def test_scenario_b_stable_one_year_after_anchor(self) -> None:
        with mock.patch(
            "intune.simulation.clock.operational_utc_now_iso",
            return_value="2027-11-27T12:00:00Z",
        ):
            self.assertTrue(self._scenario_b_passes())

    def test_stale_evidence_still_rejected_when_explicitly_old(self) -> None:
        cat = DeviceInventoryCatalogue()
        self.assertTrue(cat.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc="2027-06-01T12:00:00Z"))

    def test_future_dated_evidence_rejected(self) -> None:
        future_evidence = (datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc) + timedelta(days=2)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            sim.patch_device(SCENARIO_B_DEVICE, {"compliance_evidence_at": future_evidence})
            cat_bound = DeviceInventoryCatalogue(simulation=sim)
            self.assertTrue(
                cat_bound.compliance_evidence_stale(
                    SCENARIO_B_DEVICE,
                    now_utc=scenario_evaluation_utc_iso(),
                )
            )

    def test_m14_scenario_paths_close_with_compliant_reassessment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            m13 = Path(tmp) / "m13.db"
            d365 = Path(tmp) / "d365.db"
            scenario = DynamicsScenarioB(
                dynamics_db=DynamicsDatabase(d365),
                m13_db_path=m13,
            ).run(run_upstream=True, m13_db=WorkflowDatabase(m13))
            self.assertTrue(scenario.get("passed"), scenario)
            self.assertEqual(scenario["path_a_stock_available"].get("case_status"), "closed")
            self.assertEqual(scenario["path_a_stock_available"].get("compliance_state"), "compliant")

    def test_m15_scenario_b_passes_when_m14_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            m13 = Path(tmp) / "m13.db"
            d365 = Path(tmp) / "d365.db"
            m14 = DynamicsScenarioB(
                dynamics_db=DynamicsDatabase(d365),
                m13_db_path=m13,
            ).run(run_upstream=True, m13_db=WorkflowDatabase(m13))
            self.assertTrue(m14.get("passed"), m14)
        payload = SalesforceScenarioB().run()
        self.assertTrue(payload.get("passed"), payload)

    def test_custom_evaluation_instant_via_environment(self) -> None:
        custom_eval = "2026-12-01T00:00:00Z"
        evidence = "2026-10-01T08:00:00Z"
        with mock.patch.dict(os.environ, {"NOVA_SCENARIO_EVALUATION_UTC": custom_eval}):
            self.assertEqual(scenario_evaluation_utc_iso(), custom_eval)
            with tempfile.TemporaryDirectory() as tmp:
                sim = DeviceSimulationState(Path(tmp) / "device_state.json")
                sim.patch_device(SCENARIO_B_DEVICE, {"compliance_evidence_at": evidence})
                cat = DeviceInventoryCatalogue(simulation=sim)
                self.assertTrue(cat.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc=custom_eval))

    def test_default_anchor_documented(self) -> None:
        self.assertEqual(DEFAULT_SCENARIO_EVALUATION_UTC, "2026-11-27T12:00:00Z")
        self.assertEqual(remediation_evidence_timestamp(), "2026-11-27T10:00:00Z")

    def test_fourteen_day_boundary_stale_at_exactly_fourteen_days(self) -> None:
        cat = DeviceInventoryCatalogue()
        evidence = "2026-11-13T12:00:00Z"
        now = "2026-11-27T12:00:00Z"
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            sim.patch_device(SCENARIO_B_DEVICE, {"compliance_evidence_at": evidence})
            bound = DeviceInventoryCatalogue(simulation=sim)
            self.assertTrue(bound.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc=now))

    def test_fourteen_day_boundary_fresh_at_thirteen_days(self) -> None:
        cat = DeviceInventoryCatalogue()
        evidence = "2026-11-14T12:00:00Z"
        now = "2026-11-27T12:00:00Z"
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            sim.patch_device(SCENARIO_B_DEVICE, {"compliance_evidence_at": evidence})
            bound = DeviceInventoryCatalogue(simulation=sim)
            self.assertFalse(bound.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc=now))

    def test_invalid_evidence_timestamp_treated_as_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            sim.patch_device(SCENARIO_B_DEVICE, {"compliance_evidence_at": "not-an-iso-timestamp"})
            bound = DeviceInventoryCatalogue(simulation=sim)
            self.assertTrue(bound.compliance_evidence_stale(SCENARIO_B_DEVICE))

    def test_invalid_scenario_clock_env_falls_back_to_default_anchor(self) -> None:
        with mock.patch.dict(os.environ, {"NOVA_SCENARIO_EVALUATION_UTC": "INVALID-CLOCK"}):
            self.assertEqual(scenario_evaluation_utc_iso(), DEFAULT_SCENARIO_EVALUATION_UTC)

    def test_wall_clock_negative_control_post_remediation_stale_on_december_twelve(self) -> None:
        """Explicit now_utc reproduces CI failure window; scenario default must remain fresh."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            wf.simulate_remediation(SCENARIO_B_DEVICE)
            cat = wf.catalogue
            self.assertTrue(
                cat.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc="2026-12-12T03:30:00Z")
            )
            self.assertFalse(cat.compliance_evidence_stale(SCENARIO_B_DEVICE))