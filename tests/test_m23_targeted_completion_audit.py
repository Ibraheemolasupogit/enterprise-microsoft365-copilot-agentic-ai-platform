"""M23 targeted completion checks."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class M23TargetedAudit(unittest.TestCase):
    def test_forecast_not_realised_in_dashboard(self) -> None:
        dash = REPO / "business_transformation/output/business_value_dashboard.json"
        if dash.is_file():
            payload = json.loads(dash.read_text(encoding="utf-8"))
            self.assertIsNone(payload.get("data_provenance", {}).get("actual_realised_benefits"))
            fin = payload.get("financial_estimates", {})
            self.assertIsNone(fin.get("realised_roi"))
            self.assertEqual(fin.get("label"), "forecast_only")
        fin_path = REPO / "business_transformation/output/financial_model.json"
        if fin_path.is_file():
            model = json.loads(fin_path.read_text(encoding="utf-8"))
            self.assertIsNone(model.get("actual_realised_roi"))
            self.assertIn("cash_flow_schedule", model)

    def test_use_case_count_scenarios_a_g(self) -> None:
        pr = REPO / "business_transformation/output/use_case_prioritisation_report.json"
        if pr.is_file():
            data = json.loads(pr.read_text(encoding="utf-8"))
            self.assertEqual(data.get("use_case_count"), 7)


if __name__ == "__main__":
    unittest.main()