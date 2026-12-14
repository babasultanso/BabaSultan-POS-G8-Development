# G8 acceptance report — TEST ONLY

| Scenario | Status | Evidence / remaining action |
|---|---|---|
| POS catalog browsing and cart interactions | PARTIAL | New responsive screen and DOM stub pass. No interactive browser or real approved menu test. |
| Order saved and payment claim entered from cart | PARTIAL | Idempotent two-request path implemented; DOM mock verifies sequence. Backend workflow integration is blocked by the supplied test V8 protection failure. |
| Independent payment verification | PARTIAL | Existing backend rule retained in source; end-to-end test did not initialize because source import guard rejected test V8. |
| Mixed/partial payments | PARTIAL | Existing payment ledger still supports multiple claims; UI provides the first claim at checkout and further claims from order detail. End-to-end cases not run. |
| Kitchen stock reservation before preparation | BLOCKED | G7 FEFO allocator retained, but integration fixture was refused due missing workbook structure lock. |
| Kitchen paper ticket and safe reprint | PARTIAL | Ticket derives from the existing order; local print request and reported-failure audit tests pass. Physical printer/reprint not tested. |
| Kitchen Mode future display | PARTIAL | Separate scaffold is disabled and has no feed or state writes. No future-device acceptance. |
| Excel V8/Payroll integrity | PARTIAL | No workbook modified; zip CRC and per-sheet protections pass. Test V8 structure lock is missing and recorded source hash mismatches; owner provenance review required. |
| Browser / Excel Desktop / Online | BLOCKED | Requires actual application sessions, printer, Excel and owner/accountant acceptance. |
| Production operation | BLOCKED | TEST ONLY; no production GO. |
