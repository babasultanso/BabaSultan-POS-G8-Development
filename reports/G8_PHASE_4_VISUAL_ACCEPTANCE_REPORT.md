# G8 Phase 4 — Real Browser Visual Acceptance Report

**Result: PARTIAL**

A real Edge InPrivate window loaded `test/POS.html` from a local, synthetic-only HTTP fixture and produced genuine screenshots. The required seven-viewport, three-language, interaction, and print-preview matrix could not be completed after the Edge window became minimized and the UI automation reported user input. Do not treat this partial review as visual acceptance or production approval.

## 1. Repository and source state

- Repository: `babasultanso/BabaSultan-POS-G8-Development`
- Workspace: `C:\Users\momoa\BabaSultan_G8_GITHUB_WORKSPACE`
- Branch: `ui-development`
- HEAD before Phase 4 work: `98b7c19f9e62d2fd4267d4dd9b65a97331a711d8`
- Phase 4 implementation commit: `deead46365e2c9f8aca83cdce761b7146996c2f1`
- Working Tree was clean at start. No `AGENTS.md` was found in the repository.
- Only source change: `test/POS.html`, one CSS declaration for topbar link contrast (`test/POS.html:28`). No backend, API, database, payment, order recovery, `clean/POS.html`, or other protected file changed.
- Two actual Edge screenshots are included in `reports/evidence/g8-phase-4/`. Both were captured before the CSS contrast correction and must not be presented as evidence that the correction was verified.

## 2. Browser and fixture

- Browser: Microsoft Edge InPrivate, executable product version `159.0.4402.55`.
- Screenshot dimensions: `1280×672` for the desktop capture. The exact CSS viewport width was not measured.
- URL: `http://127.0.0.1:8768/POS.html`.
- Fixture: transient Node HTTP server bound to loopback only, with synthetic cashier, two synthetic catalog items, and one synthetic history row held in memory. No SQLite, workbook, restaurant data, payment gateway, or persistent test database was used. The API fixture did not enable order-creation or payment endpoints; its print-log endpoint was available but was not called.
- The page loaded and rendered in the real browser. After the source CSS was changed and the fixture restarted, Edge reported the InPrivate window minimized and the automation API refused further control because user input was detected. I stopped browser interaction at that point.
- Chrome was not used. Its installed executable reports `159.0.8154.58`; that is not a tested browser result.

## 3. Viewport results

| Requested width | Result | Evidence / limitation |
|---:|---|---|
| 360px | BLOCKED | No real viewport capture or overflow measurement. |
| 390px | BLOCKED | No real viewport capture or cart toggle check. |
| 600px | BLOCKED | No real viewport capture or control visibility check. |
| 768px | BLOCKED | No real viewport capture. |
| 1024px | BLOCKED | No real viewport capture. |
| 1280px | PARTIAL | A real Edge screenshot at `1280×672` showed the desktop products column on the left and cart on the right, with no horizontal scrollbar visible in the capture. The CSS viewport size was not independently measured; scrolling and the post-fix state were not checked. |
| 1440px | BLOCKED | No real viewport capture. |

The 1280 screenshot is an observed browser rendering, not a full acceptance test. It does not establish that controls below the fold, all breakpoints, or the cart-open state work at the requested dimensions.

## 4. Language results

| Language | Result | Observation |
|---|---|---|
| Arabic RTL | PARTIAL | The page loaded in Arabic and displayed RTL content in the real Edge window. The topbar Home and Kitchen links had poor contrast against the navy background. A CSS-only correction was added, but could not be reloaded and visually verified. |
| Somali LTR | BLOCKED | Not rendered in the real browser during this phase. |
| English LTR | BLOCKED | Not rendered in the real browser during this phase. |

Synthetic product/category names are deliberately English test labels. They are not restaurant catalog data and were not translated.

## 5. Interaction results

| Interaction | Result | Detail |
|---|---|---|
| Open POS page | PASS | Loaded in Edge InPrivate from the synthetic loopback fixture. |
| Load catalog and history | PASS | Two synthetic items and one synthetic order appeared in the accessibility text and screenshot. |
| Change language | BLOCKED | No real-browser language switching completed. |
| Search / choose category | BLOCKED | Not exercised in the real browser. |
| Add item / increase or decrease quantity | BLOCKED | Not exercised in the real browser. |
| Open/close cart | BLOCKED | Not exercised in the real browser. |
| Change order type | BLOCKED | Not exercised in the real browser. |
| Navigate/select test orders and inspect details | BLOCKED | A synthetic history row loaded; selection and details were not exercised. |
| Submit sale or payment | NOT RUN | Intentionally not attempted. No order-write or payment endpoint was enabled in the fixture. |
| JavaScript console errors | NOT VERIFIED | Developer tools could not be inspected before control was lost. |

## 6. Printing

- Receipt print preview: **NOT RUN**.
- Kitchen ticket preview: **NOT RUN**.
- Printed-page content and hiding of non-ticket UI: **NOT VERIFIED**.
- Physical printer: **NOT AVAILABLE / NOT TESTED**.
- No print-log request was sent and no physical print occurred. Automatic printing behavior was not changed.

## 7. Finding and correction

**Medium — low contrast in topbar navigation.** The global `a { color: #173f68 }` rule made the Home and Kitchen links difficult to read on the navy topbar in the captured Arabic desktop rendering. Added `.topbar a { color: #f3d875 }` in `test/POS.html:28`. The captured screenshot shows the issue before the correction. Because the browser could not be brought back after the fixture restart, the correction is **unverified** and the relevant visual check remains PARTIAL.

Evidence:

- [desktop-1280-ar-before-contrast-fix.png](evidence/g8-phase-4/desktop-1280-ar-before-contrast-fix.png)
- [desktop-edge-ar-before-contrast-fix.png](evidence/g8-phase-4/desktop-edge-ar-before-contrast-fix.png)

No other visual defects were accepted or ruled out; the required interaction and viewport matrix remains incomplete.

## 8. Automated checks and Git review

- JavaScript parse via Node `vm.Script`: **PASS** after the CSS-only change.
- `node engineering/g8/test_transaction_ui.cjs`: **PASS** for its synthetic recovery scenario; this does not test browser rendering, the Phase 4 interactions, or hardware.
- `git diff --check`: **PASS**.
- Git diff before commit contained only `test/POS.html`; commit contains that file and the two actual screenshots.
- No sales, payment, database, workbook, or production operations were performed.

## 9. Decision

**PARTIAL — Phase 3 is not yet eligible for visual acceptance.** A real Edge page load and one desktop screenshot are evidence of a real render, but the seven requested widths, Somali and English views, interactive cart/order checks, both print previews, and post-fix screenshot remain incomplete. Complete those items in a controllable isolated browser session and add post-fix evidence before changing this result to PASS. This report does not close G8.20, approve production, or authorize G8.21.
