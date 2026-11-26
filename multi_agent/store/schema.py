"""SQLite schema for durable orchestration task state."""

SCHEMA_VERSION = 1

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestrations (
        orchestration_id TEXT PRIMARY KEY,
        correlation_id TEXT NOT NULL,
        initiating_employee_id TEXT NOT NULL,
        coordinating_agent_id TEXT NOT NULL,
        plan_json TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestration_tasks (
        task_id TEXT PRIMARY KEY,
        orchestration_id TEXT NOT NULL,
        parent_task_id TEXT,
        a2a_remote_task_id TEXT,
        delegated_agent_id TEXT NOT NULL,
        skill_id TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        initiating_employee_id TEXT NOT NULL,
        status TEXT NOT NULL,
        input_envelope_json TEXT NOT NULL,
        output_envelope_json TEXT,
        attempt_history_json TEXT NOT NULL,
        artifact_refs_json TEXT NOT NULL,
        cancellation_state TEXT NOT NULL DEFAULT 'none',
        failure_classification TEXT,
        delegation_depth INTEGER NOT NULL,
        idempotency_key TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (orchestration_id) REFERENCES orchestrations(orchestration_id)
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_orchestration_idempotency
        ON orchestration_tasks(orchestration_id, idempotency_key)
        WHERE idempotency_key IS NOT NULL
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestration_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        orchestration_id TEXT NOT NULL,
        task_id TEXT,
        event_type TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        recorded_at TEXT NOT NULL
    )
    """,
]