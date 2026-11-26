"""Local SQLite schema — reference mirror of Dataverse contracts, not a live table export."""

SCHEMA_VERSION = 1

DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS approval_nonce_registry (
        nonce TEXT PRIMARY KEY
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_actionrequest (
        action_request_id TEXT PRIMARY KEY,
        tool_id TEXT NOT NULL,
        action_version TEXT NOT NULL,
        requester_employee_id TEXT NOT NULL,
        business_unit_id TEXT NOT NULL,
        owner_employee_id TEXT NOT NULL,
        idempotency_key TEXT UNIQUE,
        parameters_json TEXT NOT NULL,
        status TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_approvalrequest (
        approval_id TEXT PRIMARY KEY,
        action_request_id TEXT,
        fingerprint TEXT NOT NULL,
        requester_employee_id TEXT NOT NULL,
        approver_employee_id TEXT NOT NULL,
        tool_id TEXT NOT NULL,
        action_version TEXT NOT NULL,
        resource_id TEXT,
        parameters_json TEXT NOT NULL,
        status TEXT NOT NULL,
        nonce TEXT NOT NULL UNIQUE,
        created_at_utc TEXT NOT NULL,
        expires_at_utc TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (action_request_id) REFERENCES nova_actionrequest(action_request_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_approvaldecision (
        decision_id TEXT PRIMARY KEY,
        approval_id TEXT NOT NULL,
        decider_employee_id TEXT NOT NULL,
        decision TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL,
        decided_at_utc TEXT NOT NULL,
        FOREIGN KEY (approval_id) REFERENCES nova_approvalrequest(approval_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_servicerequest (
        service_request_id TEXT PRIMARY KEY,
        action_request_id TEXT,
        approval_id TEXT,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        device_id TEXT,
        requester_employee_id TEXT NOT NULL,
        business_unit_id TEXT NOT NULL,
        owner_employee_id TEXT NOT NULL,
        status TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (action_request_id) REFERENCES nova_actionrequest(action_request_id),
        FOREIGN KEY (approval_id) REFERENCES nova_approvalrequest(approval_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_purchaserequisition (
        requisition_id TEXT PRIMARY KEY,
        action_request_id TEXT,
        approval_id TEXT,
        item_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        cost_centre_id TEXT NOT NULL,
        amount_gbp_est REAL NOT NULL,
        requester_employee_id TEXT NOT NULL,
        business_unit_id TEXT NOT NULL,
        owner_employee_id TEXT NOT NULL,
        status TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (action_request_id) REFERENCES nova_actionrequest(action_request_id),
        FOREIGN KEY (approval_id) REFERENCES nova_approvalrequest(approval_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_workflowexecution (
        execution_id TEXT PRIMARY KEY,
        workflow_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        status TEXT NOT NULL,
        approval_id TEXT,
        idempotency_key TEXT UNIQUE,
        correlation_id TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        started_at_utc TEXT NOT NULL,
        completed_at_utc TEXT,
        FOREIGN KEY (approval_id) REFERENCES nova_approvalrequest(approval_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_integrationevent (
        event_id TEXT PRIMARY KEY,
        integration_target TEXT NOT NULL,
        event_type TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        dynamics_persisted INTEGER NOT NULL DEFAULT 0,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS nova_auditrecord (
        audit_id TEXT PRIMARY KEY,
        entity_logical_name TEXT NOT NULL,
        record_id TEXT NOT NULL,
        actor_employee_id TEXT NOT NULL,
        operation TEXT NOT NULL,
        detail_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_sr_correlation ON nova_servicerequest(correlation_id)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_pr_correlation ON nova_purchaserequisition(correlation_id)
    """,
)