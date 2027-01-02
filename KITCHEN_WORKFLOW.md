# Kitchen Operations workflow — G8 TEST ONLY

## Current single-computer operation

1. Cashier records a sale and a payment claim from the POS cart.
2. A second authorized user independently verifies payment. A transfer reference alone is not proof of receipt.
3. **Test-only print preview:** in `--mode test`, a cashier may print a clearly watermarked `KITCHEN TEST PREVIEW — NOT A PREPARATION RELEASE` for a `PLACED` order, including an unpaid order. It creates only a `KITCHEN_TEST` print-audit event; it does not verify payment, change order status, reserve ingredients, or authorize food preparation. This control is hidden outside test mode.
4. The manager/cashier sends only a fully verified order to preparation. The existing server reserves all recipe ingredients against imported V8 lots in one SQLite transaction; a shortage rejects the whole reservation.
5. POS creates the kitchen ticket from the saved order and prints it on the configured Windows printer. The ticket includes order number, time, order type, items, quantities, and shift; it excludes sale prices.
6. Print requests are audited locally. If the operator reports a failed print, the failure is audited and the same ticket may be printed again from the selected order; this does not create an order or change payment/inventory. The browser cannot detect printer hardware completion, so requested and operator-reported-failure are the only recorded outcomes.
7. Staff use the paper ticket. Cashier records delivery in the existing order workflow.

## Kitchen ticket lifecycle

The ticket is a deterministic view of one POS order ID, not a second sale. Reprinting uses the same order and ticket content. Current order states remain authoritative in the local ledger; the future KDS states (`NEW`, `PREPARING`, `READY`, `COMPLETED`, `CANCELLED`) do not currently change orders.

## Future Kitchen Mode

`Kitchen_Mode.html` is a separated, read-only interface scaffold with no data feed and no state-changing controls. It is intentionally disabled. No KITCHEN role, cross-device transport, or new device is introduced. Before activation, a future change needs role and session design, order/ticket relation, idempotent state events, audit rules, connection/authentication checks, device sync, stale/reconnect handling, and regression/UAT.
