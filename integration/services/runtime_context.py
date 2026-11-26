"""Shared M13 SQLite runtime for MCP and REST adapters (cross-process approval state)."""

from __future__ import annotations

import os
from pathlib import Path

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.tools.executor import ConciergeToolExecutor
from integration.paths import INTEGRATION_WORKFLOW_DB
from integration.services.enterprise_operations import EnterpriseOperationsService
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService

WORKFLOW_DB_ENV = "NOVA_INTEGRATION_WORKFLOW_DB"


def resolve_integration_workflow_db(explicit: Path | None = None) -> Path:
    if explicit is not None:
        return explicit
    override = os.environ.get(WORKFLOW_DB_ENV)
    if override:
        return Path(override)
    return INTEGRATION_WORKFLOW_DB


def build_workflow_database(path: Path | None = None) -> WorkflowDatabase:
    db_path = resolve_integration_workflow_db(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return WorkflowDatabase(db_path)


def build_transaction_authz(workflow_db: WorkflowDatabase | None = None) -> TransactionAuthorizationEngine:
    db = workflow_db or build_workflow_database()
    return TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(db))


def build_enterprise_operations(
    *,
    workflow_db: WorkflowDatabase | None = None,
    workflow_path: Path | None = None,
) -> EnterpriseOperationsService:
    db = workflow_db or build_workflow_database(workflow_path)
    authz = build_transaction_authz(db)
    return EnterpriseOperationsService(
        workflow_db=db,
        authorization_engine=authz,
        tool_executor=ConciergeToolExecutor(authz),
    )


def build_workflow_executor(workflow_db: WorkflowDatabase | None = None) -> WorkflowExecutionService:
    db = workflow_db or build_workflow_database()
    return WorkflowExecutionService(db)