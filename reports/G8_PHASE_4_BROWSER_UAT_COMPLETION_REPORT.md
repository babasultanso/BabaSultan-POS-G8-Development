# G8 Phase 4 — Browser UAT Completion

**Overall result: PARTIAL**

The repeatable browser suite passed on real installed Chrome and Microsoft Edge. The test run was performed in the available Windows workspace, not inside Codespaces; Codespaces execution remains **NOT TESTED**. Native print dialogs and physical printers were also unavailable to this automated run.

## Repository and tested source

- Repository: `babasultanso/BabaSultan-POS-G8-Development`
- Branch: `ui-development`
- Source HEAD tested: `da53fcb30a4e81204d476b830a07133fa6e4d124`
- Worktree before test setup: clean; `test/POS.html` was not modified.
- Source under test: [`test/POS.html`](../test/POS.html)
- SHA-256 of `test/POS.html`: `5199366ECF9F232DB60C78E01F3F5F9719DD37EEB273E300E22FBF69C650AD51`
- Execution host: Windows local workspace (not a Codespace), Node.js `v26.15.0`, Playwright `1.66.0`.
- Browser channels: Google Chrome `159.0.8154.58`, Microsoft Edge `159.0.4402.55`, headless real browser instances.

## Isolated test fixture

The harness is in [`engineering/g8/browser-uat/`](../engineering/g8/browser-uat/). It serves the current `test/POS.html` from a local HTTP server bound to `127.0.0.1:4177` and provides only synthetic records:

- Cashier: `SYNTHETIC-CASHIER-001`
- Shift: `SHIFT-G8-PH4-SYNTHETIC`
- Catalog: three `SYN-QA-*` products, explicitly named `SYNTHETIC QA`, with test-only prices
- History record: `G8.20-SYNTHETIC-ORDER-001`
- SQLite, Excel, production APIs, payment gateway, and restaurant/customer/staff records: not used

The fixture only permits its synthetic history query and an in-memory print request log. It refuses other non-GET application requests. The final runs recorded no refused writes and the UI did not issue any sale, payment, or business-state mutation. No sale or payment was performed.

To repeat in Codespaces, see the commands in [`engineering/g8/browser-uat/README.md`](../engineering/g8/browser-uat/README.md). On Linux, install the Playwright Chromium build before `npm test`.

## Browser and viewport results

All 42 browser/viewport/language combinations passed: 7 CSS widths × 3 languages × 2 browsers. Each test checked document overflow, product/cart placement, essential controls, mobile cart expand/collapse, product selection, quantity update, and the fixed mobile summary at the bottom of the page.

| Width | Chrome | Edge | Checked layout |
| ---: | :---: | :---: | --- |
| 360 | PASS | PASS | Products precede the cart; cart toggle works; no horizontal overflow |
| 390 | PASS | PASS | Products precede the cart; cart toggle works; no horizontal overflow |
| 600 | PASS | PASS | Products precede the cart; cart toggle works; no horizontal overflow |
| 768 | PASS | PASS | Products precede the cart; cart toggle works; no horizontal overflow |
| 1024 | PASS | PASS | Products left, cart right; no horizontal overflow |
| 1280 | PASS | PASS | Products left, cart right; no horizontal overflow |
| 1440 | PASS | PASS | Products left, cart right; no horizontal overflow |

Arabic RTL, Somali LTR, and English LTR each passed at every width in both browsers. Tests verified direction, localized error display, translated order/payment statuses, payment field accessibility labels, receipt and kitchen print labels, category controls, and no browser page errors or console error messages.

## Interaction results

**PASS** in Chrome and Edge using synthetic data:

- Initial page load and synthetic cashier/menu/history retrieval
- Search by synthetic product name and category filtering
- Adding a product; increasing and decreasing its quantity; removing it
- Changing order type to takeaway
- Selecting synthetic order history and showing its details/status
- Localized amount-error message and payment/status labels
- Mobile cart expand/collapse at every compact viewport
- No sale/payment/business mutation; fixture write refusal count remained zero

The tests did not invoke the application's confirm-sale, hold-order, or record-payment actions.

## Print results

- Customer receipt browser print-media rendering: **PASS** in Chrome and Edge
- Kitchen ticket browser print-media rendering: **PASS** in Chrome and Edge
- Receipt contains the synthetic order, synthetic lines, customer-copy label, total, and payment state.
- Kitchen ticket contains the synthetic order and lines, and omits the receipt total/payment section.
- Print-media check hides the catalog and other normal interface elements.
- The test intercepts `window.print()` only to confirm the manual button invokes it, then captures the real browser's print-media rendering and PDF output.
- Native operating-system print preview/dialog: **NOT TESTED**. Physical printer: **NOT TESTED**.
- Automatic receipt printing was not added or tested.

## Evidence and test output

The 46 browser screenshots and Playwright JSON result are saved in [`reports/evidence/g8-phase-4-automated/`](evidence/g8-phase-4-automated/). Filenames identify browser, viewport, language, or print-preview type.

Examples: [Chrome mobile 390px Arabic](evidence/g8-phase-4-automated/chrome-390-ar.png), [Edge tablet 768px Somali](evidence/g8-phase-4-automated/msedge-768-so.png), [Chrome receipt preview](evidence/g8-phase-4-automated/chrome-receipt-print-preview.png), [Edge kitchen preview](evidence/g8-phase-4-automated/msedge-kitchen-print-preview.png), [Playwright JSON results](evidence/g8-phase-4-automated/playwright-results.json).

Final recorded suite result: **44 passed, 0 failed, 0 skipped**. This includes the 42 viewport/language cases and two browser interaction/printing cases. No page errors or console errors were captured by passing tests.

## Additional checks

- `node engineering/g8/test_transaction_ui.cjs`: **PASS** — existing synthetic POS recovery regression; it explicitly does not cover browser/hardware UAT.
- `node --check` on the fixture server, Playwright config, and browser test: **PASS**.
- `git diff --check`: run before commit; result recorded in the delivery message.
- Files changed: isolated browser UAT harness, this report, and automated evidence only. No application, backend, database, Excel, or protected UI files changed.

## Gates and decision

| Gate | Result | Notes |
| --- | --- | --- |
| Chrome viewport/language matrix | PASS | 21 combinations |
| Edge viewport/language matrix | PASS | 21 combinations |
| Synthetic interactions | PASS | No sale/payment mutations |
| Receipt/kitchen print rendering | PASS | Browser print media/PDF only |
| Codespaces execution | NOT TESTED | Current agent environment was Windows local, not Codespaces |
| Native print dialog / physical printer | NOT TESTED | Requires a GUI print dialog and attached printer |
| G8 Phase 4 overall | PARTIAL | Run the documented suite in Codespaces and complete any required printer/native-dialog acceptance |

This report does not close G8.20, grant production approval, or authorize G8.21. The next engineering step is to run the documented portable suite in the intended Codespaces environment, preserve its result and screenshots, then schedule native print/printer acceptance separately if required.

## Result reconciliation — later repeat run

This report preserves the earlier standalone automated run recorded above. Its **44 passed** result and the 46 screenshots in `g8-phase-4-automated` are accurate for that run; they are not the latest suite result and should not be added to, or confused with, the later 48-case run.

The later repeat run is the authoritative latest browser-suite result and is recorded in `reports/G8_PHASE_4_VISUAL_ACCEPTANCE_REPORT.md` with its matching machine-readable output at `reports/evidence/g8-phase-4/playwright-results.json`:

- Latest recorded suite: **48 passed, 0 failed, 0 skipped, 0 flaky**.
- Browser engines: installed Chrome and Microsoft Edge on the Windows local workspace.
- Coverage: seven viewport sizes, three languages, interactions, recovery UI, and receipt/kitchen print-media rendering.
- The corresponding evidence is in `reports/evidence/g8-phase-4/`; the separate `g8-phase-4-automated` directory remains the earlier 44-test run and is retained as historical evidence.
- Codespaces execution, native operating-system print dialog, and physical-printer acceptance remain **NOT TESTED**.

The repository's current `ui-development` HEAD at this reconciliation is `510d2cdd9d46d7e8ec32bdbbb435967d1c1f7644`. No application source change is introduced by this report reconciliation. The overall gate remains **PARTIAL**; G8.20 remains open, with no production approval and no G8.21 authorization.
