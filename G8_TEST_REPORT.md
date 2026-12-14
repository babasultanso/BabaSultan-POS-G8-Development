# G8 test report — TEST ONLY

## Executed checks

| Check | Result | Evidence / limit |
|---|---|---|
| POS/Kitchen embedded JavaScript parse | PASS | Node `--check` on clean/test copies. |
| Local server/core/test Python parse | PASS | `compile()` on `START_LOCAL.py`, `local_core.py`, `test_http.py`, and G8 print audit test. |
| Clean/test POS and Kitchen source parity | PASS | Byte-identical pairs. No replacement-character or `????` placeholder runs in these pages. |
| Workbook ZIP CRC | PASS | All four clean/test V8 and Payroll ZIP containers passed CRC. |
| Workbook sheet protection | PARTIAL | 50/50 V8 and 28/28 Payroll sheets are protected in both folders. Test V8 is missing workbook-structure lock. |
| Package structure/protection verifier | FAIL / BLOCKED | `engineering/verify_package.py` stops because `test/Restaurant_V8.xlsx` has `security=None` / no `lockStructure`. Original source left unchanged. |
| G7 Python integration | BLOCKED | 17/17 setup attempts reject the same test V8 at `read_catalog_sheets`: “Workbook structure is unprotected.” No integration assertions reached. |
| G8 print event audit | PASS, 1/1 | Synthetic SQLite tests check role restriction, receipt request, kitchen readiness, failure reporting, invalid outcomes and audit rows. |
| POS DOM stub | PASS | Cart checkout, request keys, pending-payment guard, kitchen guard and print request/failure audit. Mock DOM only. |
| POS → V8 review-copy Node | PASS, 24 assertions | Existing stub regression. Not Excel acceptance. |
| Local HTTP boundary | PASS | Home/POS/Kitchen Mode/TimeClock/SyncCenter return 200; private files 404; foreign origin 403; unauthenticated requests 401. Isolated temporary database and free loopback port. |
| Remaining Node regression suites | PASS | TimeClock 29; clock 6; G6.6 roundtrip; protection guard 8; logic; Payroll G6.3 27/G6.4 33; source generation 9/9. |
| Full `engineering/run_g7_tests.py` | FAIL at source gate | Manifest passed at run start; package verifier stopped before suites due missing workbook-structure lock. Suites were run separately where independent. |

## Not executed / external gates

No Chrome/Edge visual acceptance, real printer job/failure, Excel Desktop/Online open-save-reopen, real inventory/payment UAT, owner/accountant approval, OneDrive permissions/restore, or production test occurred. No PASS is claimed for these.
