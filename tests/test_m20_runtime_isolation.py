"""M20 concurrent isolated evaluation workers."""

from __future__ import annotations

import json
import multiprocessing
import os
import unittest
from pathlib import Path

from agent_evaluation.isolation import isolated_evaluation_worker
from tests.m20_test_hygiene import reset_after_m20_tests
from intune.paths import resolve_simulation_state_path


def _worker(label: str) -> str:
    with isolated_evaluation_worker(worker_id=label):
        path = resolve_simulation_state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"worker": label, "device_overrides": {}}) + "\n", encoding="utf-8")
        return path.read_text(encoding="utf-8")


def _workflow_db_worker(label: str) -> str:
    with isolated_evaluation_worker(worker_id=label):
        db_path = Path(os.environ["NOVA_INTEGRATION_WORKFLOW_DB"])
        marker = db_path.parent / f"marker-{label}.txt"
        marker.write_text(label, encoding="utf-8")
        return str(db_path)


class M20RuntimeIsolationTests(unittest.TestCase):
    def tearDown(self) -> None:
        reset_after_m20_tests()

    def test_concurrent_workers_do_not_share_intune_overlay(self) -> None:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(processes=2) as pool:
            a, b = pool.map(_worker, ("A", "B"))
        self.assertIn('"worker": "A"', a)
        self.assertIn('"worker": "B"', b)
        self.assertNotEqual(a, b)

    def test_concurrent_workers_isolated_workflow_databases(self) -> None:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(processes=2) as pool:
            paths = pool.map(_workflow_db_worker, ("W1", "W2"))
        self.assertNotEqual(paths[0], paths[1])


if __name__ == "__main__":
    unittest.main()