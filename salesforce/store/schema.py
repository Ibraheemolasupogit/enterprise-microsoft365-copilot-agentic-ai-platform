"""Local SQLite schema — reference mirror of Salesforce Service Cloud entities."""

SCHEMA_VERSION = 2

DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_account (
        sf_account_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        dynamics_partner_id TEXT,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        updated_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_contact (
        sf_contact_id TEXT PRIMARY KEY,
        sf_account_id TEXT NOT NULL,
        name TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (sf_account_id) REFERENCES sf_account(sf_account_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_case (
        sf_case_id TEXT PRIMARY KEY,
        external_case_id TEXT NOT NULL UNIQUE,
        sf_account_id TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        subject TEXT NOT NULL,
        status TEXT NOT NULL,
        priority TEXT NOT NULL,
        permitted_device_ref TEXT,
        service_summary TEXT,
        owner_partner_contact_id TEXT,
        row_version INTEGER NOT NULL DEFAULT 1,
        sync_schema_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        updated_at_utc TEXT NOT NULL,
        FOREIGN KEY (sf_account_id) REFERENCES sf_account(sf_account_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_asset (
        sf_asset_id TEXT PRIMARY KEY,
        external_device_ref TEXT NOT NULL UNIQUE,
        sf_account_id TEXT NOT NULL,
        name TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (sf_account_id) REFERENCES sf_account(sf_account_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_external_service_request__c (
        record_id TEXT PRIMARY KEY,
        sf_case_id TEXT NOT NULL,
        external_case_id TEXT NOT NULL,
        correlation_id TEXT NOT NULL UNIQUE,
        request_status TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        updated_at_utc TEXT NOT NULL,
        FOREIGN KEY (sf_case_id) REFERENCES sf_case(sf_case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_case_activity__c (
        activity_id TEXT PRIMARY KEY,
        sf_case_id TEXT NOT NULL,
        activity_type TEXT NOT NULL,
        detail_json TEXT NOT NULL,
        message_sequence INTEGER NOT NULL,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (sf_case_id) REFERENCES sf_case(sf_case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_integration_history (
        history_id TEXT PRIMARY KEY,
        direction TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        external_reference TEXT,
        operation TEXT NOT NULL,
        status TEXT NOT NULL,
        detail_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_outbox_consumption (
        d365_outbound_event_id TEXT PRIMARY KEY,
        correlation_id TEXT NOT NULL,
        idempotency_key TEXT NOT NULL UNIQUE,
        sf_case_id TEXT,
        state TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL DEFAULT '[]',
        created_at_utc TEXT NOT NULL,
        sf_persisted_at_utc TEXT,
        dynamics_ack_at_utc TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_inbound_message (
        inbound_message_id TEXT PRIMARY KEY,
        partner_account_id TEXT NOT NULL,
        external_case_id TEXT NOT NULL,
        message_type TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        message_sequence INTEGER NOT NULL,
        processed_state TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL DEFAULT '[]',
        created_at_utc TEXT NOT NULL,
        UNIQUE(partner_account_id, inbound_message_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_dead_letter (
        dead_letter_id TEXT PRIMARY KEY,
        source_reference TEXT NOT NULL,
        correlation_id TEXT,
        failure_class TEXT NOT NULL,
        detail_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_quarantine (
        quarantine_id TEXT PRIMARY KEY,
        source_reference TEXT NOT NULL UNIQUE,
        correlation_id TEXT,
        failure_class TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL,
        cleared_at_utc TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_integration_retry_state (
        source_reference TEXT PRIMARY KEY,
        direction TEXT NOT NULL,
        correlation_id TEXT,
        attempt_count INTEGER NOT NULL DEFAULT 0,
        max_attempts INTEGER NOT NULL,
        failure_kind TEXT NOT NULL,
        failure_class TEXT NOT NULL,
        status TEXT NOT NULL,
        next_attempt_at_utc TEXT,
        last_attempt_at_utc TEXT,
        updated_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sf_reconciliation_audit (
        audit_id TEXT PRIMARY KEY,
        source_reference TEXT NOT NULL,
        correlation_id TEXT,
        actor_role TEXT NOT NULL,
        actor_employee_id TEXT NOT NULL,
        operation TEXT NOT NULL,
        outcome TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_sf_case_correlation ON sf_case(correlation_id)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_sf_integration_correlation ON sf_integration_history(correlation_id)
    """,
)