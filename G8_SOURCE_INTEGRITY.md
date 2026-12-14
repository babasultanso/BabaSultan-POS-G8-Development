# G8 source integrity record — 2026-12-14

## Workspace state

- Current directory was not a Git repository (`git status`, current branch and history unavailable). No G8 Git branch could be created. The full visible workspace was copied before edits to `../pos_G8_source_backup_20261214`; development was isolated in `../pos_G8_development`. The original runtime database and private backup ZIPs were included only in the local unmodified backup, never in the test ZIP.
- The latest visible release evidence is G7.2, with source-revision hotfix docs dated 2026-12-13. The four operational HTML files and both Excel workbooks exist in `clean/` and `test/`. `POS.html`, `SyncCenter.html`, and `BabaSultan_Home.html` are byte-identical between clean and test at baseline.
- No standalone G7 release ZIP or historical source workspace exists here; the latest extracted G7.2 files were the working baseline.

## Legacy checksum result

The inherited 121-entry `SHA256SUMS.txt` was checked before edits: **120 matched, 1 mismatched, 0 missing**. The mismatch is the test V8 workbook.

| File | Recorded SHA256 | Actual SHA256 before G8 edits |
|---|---|---|
| `test/Restaurant_V8.xlsx` | `2f40d32cbb9b65c4840d3733b5162cd6283f424e1428f22a78180716c3683b5d` | `8be4c259530ae66eb395d778212163c96889a4abbf6bb7803d8c8638a3944c46` |
| `clean/Restaurant_V8.xlsx` | `426f0c4c091d09c9ec1778f7b0fd475fbd0061eeb7a76e015ba9787f8d17a36f` | `426f0c4c091d09c9ec1778f7b0fd475fbd0061eeb7a76e015ba9787f8d17a36f` |
| `test/Payroll_Master.xlsx` | `6ce01b95060ed71c04a5d1cd1438f14fe201b25af0a4f746bd2fb6998cabba19` | `6ce01b95060ed71c04a5d1cd1438f14fe201b25af0a4f746bd2fb6998cabba19` |
| `clean/Payroll_Master.xlsx` | `53b6cef9e4d4cebeb0a61fdbc525c7f4d59652741abcf7656c636057806f54cc` | `53b6cef9e4d4cebeb0a61fdbc525c7f4d59652741abcf7656c636057806f54cc` |

All four workbook ZIP containers passed CRC. Workbook bytes are retained unchanged from baseline. The test workbook mismatch needs owner/source provenance review; no hash was forced onto it.

## Historical hash and SyncCenter guard

The user-provided historical digest `6954019cfabaf4c0f78251479ba81b5e0ba0379d91cf34289dd273a353db3800` did not match the current baseline POS source SHA256 (`345ca6c3e78745fbf1f3614af1fd559224348ee5f59b05dd490c082263075492`) or either listed V8 workbook SHA256. It is retained as historical context only.

The reported catalog-change message at `SyncCenter.html:312` is the active protective path: it stops export when a frozen order catalog hash differs from the current imported catalog. Inventory-only revisions are accepted only when that catalog hash still matches and frozen recipe checks pass. No check was disabled or relaxed.

## G8 worktree files

The release manifest at `SHA256SUMS.txt` is regenerated for the G8 package itself after all edits. It makes the G8 files reproducible by hash, while the separate legacy mismatch above remains disclosed and unresolved.
