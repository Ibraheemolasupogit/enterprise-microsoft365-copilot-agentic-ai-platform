"""Local SQLite schema — reference mirror of Dynamics 365 healthcare operations tables."""

SCHEMA_VERSION = 2

DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_case (
        case_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        device_id TEXT,
        requester_employee_id TEXT NOT NULL,
        owner_employee_id TEXT NOT NULL,
        business_unit_id TEXT NOT NULL,
        queue_id TEXT NOT NULL,
        status TEXT NOT NULL,
        priority TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        source_event_id TEXT UNIQUE,
        sla_due_at_utc TEXT,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        resolved_at_utc TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_workorder (
        work_order_id TEXT PRIMARY KEY,
        case_id TEXT NOT NULL,
        engineer_employee_id TEXT NOT NULL,
        part_item_id TEXT,
        status TEXT NOT NULL,
        scheduled_start_utc TEXT,
        correlation_id TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        completed_at_utc TEXT,
        FOREIGN KEY (case_id) REFERENCES d365_case(case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_inventory_item (
        item_id TEXT PRIMARY KEY,
        display_name TEXT NOT NULL,
        category TEXT NOT NULL,
        warehouse_id TEXT NOT NULL,
        quantity_on_hand INTEGER NOT NULL,
        reorder_level INTEGER NOT NULL DEFAULT 0,
        unit_cost_minor_gbp INTEGER NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_inventory_reservation (
        reservation_id TEXT PRIMARY KEY,
        item_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        case_id TEXT NOT NULL,
        status TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (item_id) REFERENCES d365_inventory_item(item_id),
        FOREIGN KEY (case_id) REFERENCES d365_case(case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_procurement_order (
        po_id TEXT PRIMARY KEY,
        case_id TEXT,
        item_id TEXT NOT NULL,
        supplier_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        amount_minor_gbp INTEGER NOT NULL,
        cost_centre_id TEXT NOT NULL,
        status TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        source_requisition_id TEXT,
        row_version INTEGER NOT NULL DEFAULT 1,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (case_id) REFERENCES d365_case(case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_finance_budget_line (
        cost_centre_id TEXT PRIMARY KEY,
        annual_budget_minor_gbp INTEGER NOT NULL,
        committed_minor_gbp INTEGER NOT NULL DEFAULT 0,
        spent_minor_gbp INTEGER NOT NULL DEFAULT 0,
        row_version INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_goods_receipt (
        receipt_id TEXT PRIMARY KEY,
        po_id TEXT NOT NULL UNIQUE,
        item_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        correlation_id TEXT NOT NULL,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (po_id) REFERENCES d365_procurement_order(po_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_finance_invoice_match (
        match_id TEXT PRIMARY KEY,
        po_id TEXT NOT NULL,
        amount_minor_gbp INTEGER NOT NULL,
        status TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (po_id) REFERENCES d365_procurement_order(po_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_integration_consumption (
        m13_event_id TEXT PRIMARY KEY,
        correlation_id TEXT NOT NULL,
        consumed_at_utc TEXT NOT NULL,
        case_id TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_outbound_event (
        event_id TEXT PRIMARY KEY,
        integration_target TEXT NOT NULL,
        event_type TEXT NOT NULL,
        correlation_id TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_auditrecord (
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
    CREATE INDEX IF NOT EXISTS idx_case_correlation ON d365_case(correlation_id)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_workorder_case ON d365_workorder(case_id)
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_customer_feedback (
        feedback_id TEXT PRIMARY KEY,
        case_id TEXT NOT NULL UNIQUE,
        score INTEGER NOT NULL,
        correlation_id TEXT NOT NULL,
        created_at_utc TEXT NOT NULL,
        FOREIGN KEY (case_id) REFERENCES d365_case(case_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_procurement_requisition_execution (
        source_requisition_id TEXT PRIMARY KEY,
        po_id TEXT NOT NULL UNIQUE,
        correlation_id TEXT NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_finance_po_commit (
        po_id TEXT PRIMARY KEY,
        cost_centre_id TEXT NOT NULL,
        amount_minor_gbp INTEGER NOT NULL,
        created_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_outbound_consumption (
        outbound_event_id TEXT PRIMARY KEY,
        correlation_id TEXT NOT NULL,
        d365_case_id TEXT,
        sf_case_id TEXT,
        state TEXT NOT NULL,
        reason_codes_json TEXT NOT NULL DEFAULT '[]',
        idempotency_key TEXT UNIQUE,
        created_at_utc TEXT NOT NULL,
        sf_persisted_at_utc TEXT,
        acknowledged_at_utc TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS d365_partner_field_snapshot (
        case_id TEXT PRIMARY KEY,
        partner_account_id TEXT NOT NULL,
        partner_status TEXT,
        maintenance_progress TEXT,
        parts_availability TEXT,
        estimated_completion_at_utc TEXT,
        repair_confirmed INTEGER NOT NULL DEFAULT 0,
        external_feedback_summary TEXT,
        last_inbound_message_id TEXT,
        message_sequence INTEGER NOT NULL DEFAULT 0,
        row_version INTEGER NOT NULL DEFAULT 1,
        updated_at_utc TEXT NOT NULL,
        FOREIGN KEY (case_id) REFERENCES d365_case(case_id)
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_partner_inbound_message
    ON d365_partner_field_snapshot(last_inbound_message_id)
    WHERE last_inbound_message_id IS NOT NULL
    """,
)