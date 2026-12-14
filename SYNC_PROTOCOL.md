# G7.2 sync protocol — FEFO review copies

1. The Owner imports a protected, current V8 file into Home. The import validates active products and frozen recipes, approved OpeningLots, Receiving rows tied to approved Bills, and all existing lot-issue/FEFO links. Orders keep their original catalog hash and frozen recipe/price.
2. When a fully paid order moves to `KITCHEN`, the local SQLite transaction creates PrepUsage per component and allocates real source lots in FEFO order (earliest expiry, then received date; no-expiry lots last). The complete reservation is atomic: if any ingredient is short, no component is posted locally. The reservation remains after `CANCEL_REVIEW` because the physical preparation occurred.
3. Manager/Accountant/Owner selects the latest protected V8 in SyncCenter and runs the G7 POS review. The snapshot SHA256, current source file, order IDs, frozen recipes, payment accounts, existing row IDs, capacity and the inventory event graph are checked before producing a copy.
4. The downloaded review copy writes Orders and SaleLines workflow states without marking Orders completed; it adds PrepUsage inputs and LotIssues inputs. Every newly created LotIssues row receives a FEFO_Review row at the same physical row number. `LotIssues.J` is always `معلق`. `FEFO_Review.A` contains the corresponding issue ID, while its review date, decision, reviewer, exception reason and notes remain blank.
5. A human inventory reviewer opens the copy in Excel, checks the actual lot, expiry, stock availability and historical context, then records the FEFO decision and reviewer according to V8 controls. A no-expiry lot or an out-of-order exception requires `استثناء معتمد` and a written reason. The POS exporter never writes `معتمد`, `مرفوض`, a reviewer identity or a reason.
6. After human review, save a new version and preserve the original, review copy and reports. If the Owner imports that reviewed copy into POS, the stable issue ID and immutable fingerprint reconcile its `معلق`/`معتمد`/`مرفوض` state without double-deducting. A conflicting fingerprint blocks import. A rejected issue does not release a physically consumed local reservation.
7. Receipts remain separate: only previously verified payments are drafted into `Receipts`; the workbook confirmation cell remains untouched. Orders are not completed and no COGS, Journal, TrialBalance, DailyClose or bank reconciliation is auto-approved.

Capacity limits: Orders rows 5–404, SaleLines 5–804, Receipts 5–704, PrepUsage/LotIssues/FEFO_Review rows 5–1204. A shortage or insufficient aligned FEFO row slots blocks the entire review-copy build; no source workbook is modified.

The TimeClock handoff remains localStorage based, expires after 30 minutes, contains no PIN, validates SHA256 and is consumed once. It is a separate Attendance/Payroll path. Neither path writes directly to Excel Online. Browser, Excel Desktop/Online, formula recalculation, printing, external permissions, and production acceptance remain open gates. **NO PRODUCTION GO.**


### G7.2 source revision and pending-order rule

The POS snapshot includes the exact `source_sha256` of the currently imported V8 workbook. SyncCenter must receive that exact workbook byte-for-byte. If an order was placed before a workbook-only inventory correction (such as a lot expiry correction), its `source_hash` can differ; transfer is allowed only when the order's immutable `catalog_hash` equals the current snapshot `catalog_hash`. The frozen recipe version and every ingredient quantity are then verified against the selected workbook's approved `RecipeVersions`. If catalog hashes differ, SyncCenter blocks transfer for owner review. Never bypass this check by manually editing SQLite or by using a stale workbook.


## G8 interface boundary

The cashier confirmation remains in the local POS. It does not change the V8 export format or approval rules. Pending payment claims are not receipts. The UI uses the existing SyncCenter review-copy workflow and the exact imported source hash/catalog checks. Reprinting only adds a local print/audit event and cannot create another sale or export row.
