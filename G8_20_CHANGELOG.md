# BABA SULTAN G8.20 — CHANGELOG

## Scope

Development copy: `C:\Users\momoa\OneDrive\Desktop\project Baba Sultan\pos_G8_20_TRANSACTION_RELIABILITY`
Reference copy was not edited. `runtime/` was deliberately excluded from both the working copy and baseline because it contains `g7.sqlite` and private backup ZIPs whose data could not be safely classified as synthetic. All 139 non-runtime source files match byte-for-byte at the pre-change checkpoint.

## Changes

- `engineering/g7/local_core.py`: added authenticated `GET /api/operations/{sale-key}` recovery view. It looks up the existing order by its durable unique idempotency key and reports the order/payment lifecycle; it does not create a replacement order. Existing UNIQUE constraints on `orders.idem` and `payments.idem`, request-hash conflict checks, payment/order foreign key, and per-request `BEGIN IMMEDIATE` transactions are reused. No schema migration was required.
- `test/POS.html`: new sale and payment attempt keys are UUIDs persisted before network requests in browser localStorage. Pending order payload and nonsensitive payment metadata are retained. Payer, reference, and evidence values are intentionally not stored. The page blocks a second checkout while an outcome is ambiguous and adds a trilingual “Restore previous sale” action. Recovery queries the saved operation first; if the order is absent it replays the same order key and exact saved order payload; if payment is absent it uses the same payment key. It does not mint a replacement key on connection failure.
- `engineering/g8/test_transaction_reliability.py`: four isolated SQLite tests for lost responses, Core restart, idempotent replay and request conflict, independent verification, concurrent duplicate requests, audit-chain integrity, and SQLite integrity/foreign-key checks.
- `engineering/g8/test_transaction_ui.cjs`: fake-DOM/fake-HTTP UI tests for a committed order with a lost response, page reload using retained storage, payment response loss, same-key recovery, a distinct new sale, and omission of payer/evidence from localStorage.
- `engineering/run_g7_tests.py`: includes the G8.20 Python and UI tests in the complete regression runner.
- `SHA256SUMS.txt`: refreshed development package hashes, including new tests.

No accounting policy, inventory/FEFO calculation, V8 workbook, payment approval rule, historical record, or backend architecture was changed. Order creation and payment recording remain separate transactions; this phase adds durable correlation and recovery instead of representing an unrecorded payment as approved.
