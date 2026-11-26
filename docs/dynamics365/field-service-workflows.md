# Field Service workflows (M14 simulation)

## Path A — stock available

When `INV-SYN-BATTERY-07` has sufficient quantity:

1. Reserve stock in `d365_inventory_reservation` with optimistic concurrency on inventory rows.
2. Create `d365_workorder` assigned via `FieldServiceRoutingEngine`.
3. Complete work order and resolve linked case.
4. Emit M15 `salesforce_case_sync` outbound contract (design-only).

## Path B — procurement

When `INV-SYN-MOTHERBOARD-07` is out of stock:

1. Create `d365_procurement_order` with supplier mapping from `suppliers.json`.
2. Commit budget in minor GBP units against `d365_finance_budget_line`.
3. Invoice match must equal PO amount exactly (`INVOICE_AMOUNT_MISMATCH` on drift).
4. Emit M15 outbound event when procurement path completes.

## Routing

Engineers are selected from `engineers.json` by queue and spare-part category. If no skilled engineer is available, the engine falls back to queue membership.