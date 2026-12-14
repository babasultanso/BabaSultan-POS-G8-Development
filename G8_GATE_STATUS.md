# Baba Sultan G8 gate status ? TEST ONLY

| Gate | Status | Evidence and open work |
|---|---|---|
| G8.01 Source integrity | PARTIAL | Full original workspace backed up before edits; workbook bytes untouched. Legacy manifest had 120/121 matches. `test/Restaurant_V8.xlsx` actual SHA256 `8be4c259530ae66eb395d778212163c96889a4abbf6bb7803d8c8638a3944c46` differs from recorded `2f40d32cbb9b65c4840d3733b5162cd6283f424e1428f22a78180716c3683b5d`; its structure lock is also missing. Review source provenance with owner. |
| G8.02 Architecture review | PARTIAL | Existing local SQLite, Windows loopback server, protected V8 source and SyncCenter preserved. No Git repository exists, so a separate folder branch was used. |
| G8.03 UX design system | PARTIAL | POS design and tokens implemented; Home, SyncCenter and TimeClock were not visually redesigned. |
| G8.04 Cashier POS | PARTIAL | Responsive cashier/cart flow implemented; DOM stub passes; browser and UAT are open. |
| G8.05 Checkout simplification | PARTIAL | Cart action saves order and records a payment claim with idempotency; independent verification is preserved. End-to-end import is blocked by test V8 structure. |
| G8.06 Kitchen separation | PARTIAL | Disabled Kitchen Mode scaffold and audited reprint path implemented. Physical printer and operator UAT not run. |
| G8.07 Single-device operation | PARTIAL | Existing loopback-only local server retained; isolated localhost boundary suite passes. Live order operation remains blocked by the supplied test workbook import guard. |
| G8.08 Future Kitchen Display | PARTIAL | Separate disabled scaffold exists without feed, authentication or state transitions. No second device was added. |
| G8.09 Excel integration | PARTIAL / BLOCKED | SyncCenter checks unchanged. Test workbook hash/protection discrepancy blocks import and the integration suite. No check was weakened. |
| G8.10 Security and permissions | PARTIAL | Existing roles and audit retained. Print API role, state and failure guards pass synthetic tests. Full payment/stock integration could not initialize. |
| G8.11 Full regression | PARTIAL / BLOCKED | 24 POS to V8 assertions and all independent Node suites pass. G8 print audit 1/1 and HTTP boundary pass. Package verifier and all 17 G7 integration setups are blocked by missing test workbook structure lock. |
| G8.12 User acceptance | PARTIAL | Repeatable test scenarios documented; owner UAT not performed. Inventory/payment UAT is blocked by source import validation. |
| G8.13 Packaging | PARTIAL | G8 file manifest matches the package contents. Test ZIP is delivered for review with the source blocker disclosed; it is not a runnable or production-approved release until a valid owner-approved test V8 is supplied. |

**Release decision: TEST ONLY / NO PRODUCTION GO.** Build, Node mocks, or ZIP integrity do not prove real printer, browser, Excel, or user acceptance.
