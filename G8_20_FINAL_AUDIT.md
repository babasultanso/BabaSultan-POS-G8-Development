# BABA SULTAN G8.20 — FINAL TRANSACTION RELIABILITY AUDIT

## Executive decision

**G8.20 status: PARTIAL. Do not proceed to G8.21 or live restaurant operation.** The code and isolated regression suite now demonstrate same-key recovery after a lost response and Core restart. A real browser restart/refresh, cashier workstation, and operational data environment were not exercised. The original runtime data was excluded from the clone for safety, so the baseline is an exact copy of all source/assets except runtime state.

This is a local test-only engineering result, not operational acceptance. No production database, restaurant transaction, payment, inventory posting, or migration was used.

## 1. Source and development versions

- Reference: `C:\Users\momoa\OneDrive\Desktop\project Baba Sultan\pos_G7_2_V8_INTEGRATED_RC_TEST_ONLY`
- Development: `C:\Users\momoa\OneDrive\Desktop\project Baba Sultan\pos_G8_20_TRANSACTION_RELIABILITY`
- Pre-change baseline copy: `C:\Users\momoa\OneDrive\Desktop\project Baba Sultan\pos_G8_20_TRANSACTION_RELIABILITY\G8_20_BASELINE`
- Pre-change hashes: `G8_20_SOURCE_HASHES_PRE.txt` in the development root. At that checkpoint, all 139 non-runtime source files matched the reference, development copy, and baseline. Post-change verification confirmed the reference and baseline still match those 139 hashes.
- `runtime/` was excluded because it contains `runtime/test/g7.sqlite` and `runtime/test/backups/*PRIVATE*.zip`. The data was not read, copied, or used. Therefore the backup is **not a complete byte-for-byte clone of runtime state**.
- No `.git` directory exists in the reference or clone; Git HEAD/branch/status are unavailable. No GitHub was used.

## 2. SHA-256 evidence

| File | Reference/pre-change SHA-256 | Development/post-change SHA-256 |
|---|---|---|
| `test/POS.html` | `2f4f85ecd16fde9d4520b1f61a60fc8ee704544a1e26a55144e1677b4ce75b51` | `634f287620b187554d56762cab7526cecb3cee6ab181b9df88cd95c7686c890e` |
| `engineering/g7/local_core.py` | `7183ae925532fe93e69d67245ee1bc1cf5c491e0a624b0c5be912408ab55a357` | `0dfc19548547abeed4f83c45732a7f6583774098b48b02787e689664db81af85` |
| `engineering/run_g7_tests.py` | `c84ac7bc81a43adddbda5c4b9e8dc79ef1f77fa54d1af68c8be4d7eea3fbf18b` | `11666708187b0d028c25965c110451c9f4a91d5f519e5d1a7e17c44d29aa8c2d` |
| `test/Restaurant_V8.xlsx` | `219e8ac4c8f6cda9c8c2a9630d5ac7c6126a602c4bca58ff1e5a4d6f426230a1` | same |

The reference was re-hashed after implementation and remained identical to the pre-change hashes for all 139 non-runtime files. The development V8 workbook is unchanged.

## 3. Modified and added files

- `engineering/g7/local_core.py` — added `Core.operation_view` and authenticated `GET /api/operations/{idem}`. Evidence: `operation_view` around line 659; recovery route around line 1047. Lifecycle projection includes `ORDER_CREATED`, `PAYMENT_PENDING`, `PAYMENT_RECORDED`, `PAYMENT_REQUIRES_VERIFICATION`, `PAYMENT_APPROVED`, and `CANCELLED`. Lookup is by the order’s existing unique `idem`, and includes the persisted linked payment records.
- `test/POS.html` — durable attempt loading/storage and recovery helpers around lines 22–32; product/checkout recovery controls around lines 39–49. UUIDs are created once and persisted before POST. Product add/hold/checkout are locked while the request outcome is ambiguous. “Restore previous sale” retrieves the order by key or replays the exact order payload with that same key; payment retry reuses its saved UUID. Payer, reference, and evidence are deliberately not written to localStorage. If the payment request never reached SQLite, the cashier may need to re-enter only those payment details; the order is restored without re-entering it.
- Added `engineering/g8/test_transaction_reliability.py` and `engineering/g8/test_transaction_ui.cjs`.
- Updated `engineering/run_g7_tests.py` and `SHA256SUMS.txt`.
- `G8_20_CHANGELOG.md` records the change rationale. No source edits exist outside the development directory.

Existing SQLite UNIQUE constraints already cover order and payment idempotency. The HTTP handler already wraps POST requests in `BEGIN IMMEDIATE`; each order and payment write/audit event commits atomically within its request. Order and payment are still separate requests, by design; recovery now addresses the intermediate saved-order/no-payment state without changing accounting semantics.

## 4. G8.20 scenario results

| Scenario | Result | Evidence/limit |
|---|---|---|
| Same order key, same payload | PASS | Replayed order ID is unchanged.
| Same order key, altered payload | PASS | Rejected with HTTP-style 409 `Problem`.
| Saved order, response dropped, Core restarted | PASS | New Core instance recovers the same order from SQLite.
| Same payment key after lost response/restart | PASS | Existing payment is returned; no second row.
| Same payment key, altered amount/payload | PASS | Rejected with 409.
| Two concurrent submissions with one order key | PASS | Four test workers produced one order row.
| Two concurrent submissions with one payment key | PASS | Four test workers produced one payment row.
| Partial cash claim and independent approval | PASS | Cashier self-approval rejected; separate Manager verification succeeded.
| EVC claim / separate verification | PASS in prior regression | Existing G7 integration tests exercised electronic claim and separate approval.
| SQLite integrity, foreign keys, audit chain | PASS | Integrity check `ok`; no FK violations; test recomputed every audit hash link.
| POS reload/reopen simulation after lost order response | PASS in DOM mock | A new VM page with retained storage recovered the single committed order and then recorded one payment. This is not a real browser test.
| Lost payment response and manual partial-payment recovery | PASS in DOM mock | Committed payment was found after reload; no second payment row.
| New sale after completed prior checkout | PASS in DOM mock | New UUID created a distinct order.
| Cancellation/returns/role regression | PASS in prior regression | Existing suite stayed green.

## 5. Test execution

Final command: `py -3 engineering/run_g7_tests.py` from the development directory with `PYTHONDONTWRITEBYTECODE=1`. Final result: **ALL LOCAL G7.2/G8 REGRESSION CHECKS PASSED**.

- SHA-256 manifest: 141 entries passed.
- Package structure/protection: pass; ZIP CRCs, 78 protected sheets per pair, structure, formulas and boundary locks passed.
- Prior Python integration: 17/17 passed.
- Local HTTP boundary: pass (pages 200, private workbook/database 404, foreign origin 403, unauthenticated endpoints 401), using a temporary data directory and random loopback port.
- New G8.20 Python recovery tests: 4/4 passed.
- New G8.20 POS DOM recovery test: passed.
- Previous POS/V8, TimeClock, clock, G6.6, logic, Payroll, source-generation and G8 print tests: passed.
- One first attempt at the complete runner failed because the new Node harness used a path relative to a different working directory. The harness was corrected; the final full run above passed.

## 6. Not tested

- Real Chrome/Edge refresh and close/reopen against the local server. DOM tests use fake `fetch`, DOM elements and a persistent Map standing in for localStorage.
- Actual server process kill at each network boundary; restart coverage reopened Core against the same temporary SQLite file.
- Physical receipt/kitchen printer; Excel Desktop/Online recalc and save/reopen; user acceptance; live payment verification; OneDrive synchronization/ACLs.
- Storage eviction/corruption in a real browser profile. The UI blocks new checkout if saved attempt data is malformed; it cannot reconstruct the UUID if the user or system has cleared all browser storage.

## 7. Remaining risks

| Severity | Risk | Mitigation/closure evidence required |
|---|---|---|
| High | No real browser acceptance yet; localStorage behavior, browser profile policy, and post-restart login must be verified on the cashier workstation. | Run controlled test-only UAT with a disposable DB; demonstrate lost response, refresh, close/reopen, server restart, and no duplicate order/payment.
| Medium | `runtime/` is excluded from the development clone and the app default data path remains under the project directory. Do not point it at restaurant data or a synced OneDrive runtime during test. | Use an explicit isolated `--data-dir`; verify ACL and synchronization policy before any operational trial.
| Medium | Payment data fields are not persisted in the browser. If a payment never reached the server, recovery keeps the same payment UUID but cashier must re-enter payer/reference/evidence. | Verify this privacy/re-entry behavior in supervised UAT. The order itself is not re-entered.
| Medium | Browser storage can be cleared or evicted outside the application. | Keep browser profile storage intact until the pending operation is reconciled; test support procedure for unreadable pending state.
| Medium | Order and payment remain separate DB transactions. An order with no recorded payment remains `PAYMENT_PENDING` and is recoverable, not atomically paid. | Confirm cashier/manager workflow handles pending state and independent verification.
| Low | G8.20 lifecycle state is computed from current order/payment rows rather than persisted in a separate operations table. | Current source-of-truth rows are unique and durable; review if later requirements need a full immutable operation event stream.

## 8. Gate status

| Gate | Status | Reason / closure condition |
|---|---|---|
| G8.20.01 Source Protection | PARTIAL | Reference unchanged and 139-file source baseline matched, but `runtime/` was excluded to avoid copying private/unclassified data.
| G8.20.02 Persistent Idempotency | PARTIAL | Backend and DOM simulations pass; real browser reload/close test remains.
| G8.20.03 Order/Payment Recovery | PASS (synthetic) | Same order/payment keys recover existing records; approval remains separate. Operational approval is still external.
| G8.20.04 Crash/Network Recovery | PARTIAL | Lost-response, reload VM, Core restart and concurrency simulations pass; real browser/server fault injection remains.
| G8.20.05 Cashier Recovery UI | PARTIAL | Trilingual messages and recovery control exist; no rendered browser/operator acceptance.
| G8.20.06 Database Integrity | PASS (synthetic) | UNIQUE replay, transaction serialization, FK/integrity and audit-chain checks pass on disposable SQLite.
| G8.20.07 Regression | PASS | Final complete prior + G8.20 test runner passed.
| G8.20.08 Final Audit | PARTIAL | Evidence report complete; external and workstation checks remain open.

## Final disposition

G8.20 is **PARTIAL, not PASS**. The source tree was preserved and the transaction recovery change is verified in synthetic local tests. Do not proceed to G8.21 or use real restaurant transactions until the browser/workstation recovery scenarios and isolated data-path/ACL controls are verified.
