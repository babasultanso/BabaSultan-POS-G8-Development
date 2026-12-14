# G7.2 data contracts

| Record | Required stable fields | Immutable point | External status |
| --- | --- | --- | --- |
| Menu import | Protected V8 byte SHA256, canonical approved catalog SHA256, USD price in cents, SKU, recipe version, ingredients, period | On import; existing order lines retain original snapshot | Owner can import a newer protected source; never reinterpret an earlier sale |
| Order | BSO-* ID; unique client request key; cashier ID; shift ID; type; created UTC; frozen lines and total | SQLite commit; HELD revision checked on edit/submit | HELD → PLACED → KITCHEN → DELIVERED; unpaid unprepared cancellation CANCELLED, recorded payment or preparation CANCEL_REVIEW |
| Sale line | BSL-* ID; SKU, name, qty, unit price cents, recipe version and full recipe snapshot | Order commit | Excel review copy; line state advances only in a separate copy after kitchen events |
| Payment claim | BSP-* ID; unique request key; method, amount cents, payer, optional provider reference, evidence, recorder, created UTC | SQLite commit | RECORDED → VERIFIED/REJECTED only after independent verification; confirmed Excel receipt still needs separate review |
| Return request | BSR-* ID; unique request key, original order ID, amount, reason, actor | SQLite commit | REVIEW; no refund or reversal |
| Sync snapshot | BS-G7-POS-SNAPSHOT-1; mode; current catalog hash; exact latest imported V8 source SHA256; audit tip timestamp; non-held orders; prep_usage and lot_issues arrays; canonical sorted-key JSON SHA256 | During preview | The selected workbook must match the latest imported source bytes; an older order may cross an inventory-only workbook revision only when its frozen catalog hash still matches current catalog and its frozen recipe is independently revalidated |
| Prep usage | G7-PREP-* ID; order ID; sale-line ID; ingredient; quantity per unit; prepared units; consumed qty; weighted unit cost and cost; local prep date | SQLite transaction when ORDER_KITCHEN commits | `PrepUsage` A-E and L in V8 review copy; formula columns remain untouched |
| Lot issue | G7-ISS-* ID; prep ID; ingredient; actual source lot ID; allocated qty; source lot unit cost; issue date; sync state | Same SQLite transaction as PrepUsage | `LotIssues` A-E/G/H/J with J=`معلق`; no approval in the POS exporter |
| FEFO review | Exact LotIssue ID in the same physical row; reviewer date/decision/name/reason are human inputs | Human review only | `FEFO_Review.A` is seeded; B/G/H/I/L remain blank; no automated approval |
| TimeClock | Existing version 3 and reasonSchema 1; historic event IDs, UTC/local dates, reasons | Existing V4 event sequence | Independent local backup and 30-minute consumed-once handoff |

Amounts use integer USD cents in POS. Workbook review fields use USD numeric values, preserving workbook date serials and frozen recipe version. No arbitrary typed values are inserted into formula, approval, account or closed-period cells.

| POS event | V8 review copy mapping | Recognition |
| --- | --- | --- |
| Order | Orders A ID, B date, C type, D cashier, E `جديد` or `قيد التحضير`, F zero discount | Never auto-completed; no revenue recognition by this exporter |
| Line | SaleLines A ID, B order ID, C SKU, D qty, E frozen unit price, F follows POS stage (`بانتظار التحضير` / `تم التحضير` / `مباع` / `تالف بعد التحضير`), O frozen recipe version | Existing workflow state may advance in the separate review copy; no direct journal or COGS approval |
| PrepUsage | A ID, B SaleLine ID, C ingredient, D quantity per unit, E weighted unit cost, L prep date | Formula columns F:K are preserved; SaleLine must have a prepared state |
| LotIssues | A ID, B issue date, C `تحضير`, D PrepUsage ID, E actual source lot ID, G quantity, H lot cost, J `معلق` | No issue is approved until the V8 human review accepts the exact paired FEFO row |
| FEFO_Review | A equals LotIssues A on the same physical row | B/G/H/I/L left blank by POS export |
| Verified payment | Receipts A ID, B date, C matched V8 account, D "عميل", E order ID, F amount, H payer, I optional reference, J evidence | G remains unconfirmed, so no accepted collection |
| Local return state | Review report and immutable local audit | No refund or reversal; prepared stock remains reserved |
| CANCELLED / unprepared CANCEL_REVIEW | Review report only | No new order, sale line, receipt, preparation or lot issue |
| Prepared CANCEL_REVIEW | Order remains `قيد التحضير`; SaleLines uses `تالف بعد التحضير`; prep/lot rows are still exported pending review | Physical consumption is not released or reversed automatically; no new receipt is inserted |

Approved receipts require a unique V8 Accounts entry for the payment method. Without it the entire review export blocks; it never silently drops a payment. Existing IDs must match immutable fields before reusing a workbook.

## FEFO and no-double-deduction rules

The local allocator reserves lots at the kitchen transition, using earliest expiry then receipt date; no-expiry lots sort last. Snapshot rows preserve the same deterministic lot order. Source imports reserve existing pending/approved V8 issues in the imported lot balances. If a local issue ID reappears with the same immutable fingerprint, it is marked `SOURCE_PENDING` or `SOURCE_APPROVED` and is not deducted a second time. A rejected source issue remains locally reserved because the kitchen already prepared it; stock corrections require a separate documented operation.


## G8 local UI and print events

- Cart confirmation creates/reuses the order idempotency key, then creates/reuses one payment-claim key. If the second request fails, the saved order remains selected and the same keys can retry. No print result or payment verification is inferred from this UI sequence.
- `print_events` stores local order ID, `RECEIPT`/`KITCHEN`, `REQUESTED`/`FAILED`, actor and timestamp. `audit` records each event. The POS records a request before opening the browser print dialog; an operator may separately report failure. Browser APIs do not confirm hardware success.
- Kitchen tickets are derived from an order and never create sale/inventory/payment rows. `Kitchen_Mode.html` is disabled and does not read order data.
