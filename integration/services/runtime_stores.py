"""Shared access to local M14/M15 stores for integration reads."""

from __future__ import annotations

import json
from pathlib import Path

from dynamics365.paths import DATA_DIR as D365_DATA
from dynamics365.paths import DYNAMICS_DB
from dynamics365.store.database import DynamicsDatabase
from salesforce.paths import FIXTURES as SF_FIXTURES
from salesforce.paths import SF_DB
from salesforce.store.database import SalesforceDatabase


def open_dynamics_database(path: Path | None = None) -> DynamicsDatabase:
    db_path = path or DYNAMICS_DB
    db = DynamicsDatabase(db_path)
    if db.count_rows("d365_inventory_item") == 0:
        catalog = json.loads((D365_DATA / "inventory_catalog.json").read_text(encoding="utf-8"))
        budgets = json.loads((D365_DATA / "finance_budgets.json").read_text(encoding="utf-8"))
        db.seed_inventory_from_catalog(catalog["items"])
        db.seed_finance_budgets(budgets["budget_lines"])
    return db


def open_salesforce_database(path: Path | None = None) -> SalesforceDatabase:
    db_path = path or SF_DB
    db = SalesforceDatabase(db_path)
    if db.count_rows("sf_account") == 0:
        fixtures = json.loads(SF_FIXTURES.read_text(encoding="utf-8"))
        db.seed_from_fixtures(fixtures)
    return db