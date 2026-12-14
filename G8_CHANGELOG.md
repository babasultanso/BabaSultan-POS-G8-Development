# Baba Sultan G8 Professional POS — change log

**TEST ONLY / NO PRODUCTION GO**

## Baseline

- Isolated from the visible G7.2 workspace on 2026-12-14. The original workspace was copied to `../pos_G8_source_backup_20261214` before edits. No Git metadata exists here, so the development copy is a folder-isolated branch.
- G7.2 source UI/engine was retained and incrementally updated; no system rewrite.
- `clean/Restaurant_V8.xlsx`, `test/Restaurant_V8.xlsx`, both Payroll workbooks, and all four source workbook copies were not modified.
- Known source integrity issue: the inherited SHA manifest records `test/Restaurant_V8.xlsx` as `2f40d32c…`; the actual supplied file is `8be4c259…`. Clean V8 still matches `426f0c4c…`. No expected hash was forced onto the files. See `G8_GATE_STATUS.md`.

## Implemented

- Reworked POS visual hierarchy using the requested navy/gold/neutral tokens, larger touch targets, responsive browse/cart layout, clearer cart editing, and selected-language persistence.
- Streamlined placed-order entry to one cart action that saves the order, then records the entered payment claim with stable idempotency keys. Payment remains unverified until an independent authorized reviewer confirms receipt. Partial amounts remain supported. If payment recording errors after the order commit, the same request key can safely retry; no success is shown until the payment response returns.
- Preserved manager-only exceptions, catalog/source checks, role restrictions, payment policy, and full-verification-before-kitchen/inventory behavior. No product, price, recipe, or payment method was invented.
- Added a locally served `Kitchen_Mode.html` future interface scaffold, explicitly disabled and disconnected from order data. Current one-computer paper-ticket workflow remains.
- Added local audited print request and operator-reported failure events. Reprint calls reuse the same order. The UI makes no claim to detect physical printer success.
- Added G8 design, kitchen, data-contract, sync, acceptance, and gate documentation.

## Not changed

No Excel bytes, workbook structure, accounting decisions, inventory policy, payment-provider integration, role permissions, closed periods, production data, or multi-device operation were changed.
