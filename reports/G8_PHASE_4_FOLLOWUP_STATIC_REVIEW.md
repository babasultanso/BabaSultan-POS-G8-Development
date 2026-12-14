# G8 Phase 4 — Follow-up Static Review

**Result: STATIC CHECKS PASS; VISUAL ACCEPTANCE REMAINS PARTIAL**

## Scope and source

- Repository: `babasultanso/BabaSultan-POS-G8-Development`
- Branch: `ui-development`
- Review base HEAD: `4b2239378778883952df857e7683de2ab89bdd01`
- Source reviewed: `test/POS.html`
- Source blob at review: `87087f4d607581e521ff450d248b1ab84aaa49fc`
- This review is a static source check. It does not replace the real-browser acceptance matrix in `G8_PHASE_4_VISUAL_ACCEPTANCE_REPORT.md`.

## Completed checks

| Check | Result | Evidence |
|---|---|---|
| JavaScript syntax parse | PASS | Extracted inline script parsed with `new Function`; no syntax exception. This does not execute browser behavior. |
| DOM ID references | PASS | 58 unique HTML IDs; no duplicate IDs; every literal ID reference through the page's `$()` helper resolves to an ID in the HTML. |
| Translation coverage for static `data-key` labels | PASS | All 36 unique `data-key` values exist in each of ar/so/en dictionaries after combining base and extra dictionaries. |
| Translation dictionary size | PASS | 109 keys found in each language dictionary after combining both dictionary layers. |
| Corrupted question-mark text scan | PASS | No run of three or more question marks remains in the source. |
| Print invocation audit | PASS — static only | One `window.print()` call exists, inside `printTicket()`; receipt and kitchen print buttons are the explicit event entry points. This does not verify print-dialog rendering or a physical printer. |
| Responsive rule presence | PASS — static only | CSS contains breakpoints at 1100px, 1023px, and 600px, plus reduced-motion and print rules. This does not verify rendered layout at those widths. |

## Source correction confirmed

The Arabic pending-sale storage error message is now readable:

`تعذر حفظ بيانات البيع المعلّق في هذا المتصفح؛ لم يُرسل أي طلب.`

The Somali and English variants remain present. The old corrupted Arabic question-mark string is absent.

## Remaining limitations

- Real-browser verification is still incomplete for 360, 390, 600, 768, 1024, 1280, and 1440 CSS-pixel viewports.
- Arabic visual review after the latest source correction, Somali rendering, and English rendering remain unverified.
- Search, category selection, cart interactions, order navigation, receipt preview, and kitchen-ticket preview still require real-browser acceptance evidence.
- A physical printer has not been tested.
- No real sale, payment, production API, or restaurant data was used or tested in this static review.
- G8.20 remains PARTIAL/BLOCKED; this review does not close it or authorize G8.21, merge, or deployment.

## Decision

**Static source checks PASS. Phase 4 overall remains PARTIAL and is not approved for operational use.** Complete the real-browser matrix and capture post-fix evidence before marking visual acceptance complete.


## Additional follow-up finding

### F4-UI-01 — Cart remains editable while a pending sale recovery is active

**Status: OBSERVED IN SOURCE — NOT CHANGED**

In `renderProducts()`, product buttons are disabled when `pendingSale` exists. However, `renderCart()` creates quantity inputs and remove buttons without disabling them or checking `pendingSale`. During recovery, a cashier can therefore change the visible cart while the recovery operation continues using the persisted `pendingSale.orderPayload`.

This can make the visible cart disagree with the operation being restored. The safe correction likely belongs with the G8.20 recovery-state UX and must be reviewed against the idempotent recovery contract. It was deliberately **not changed** in this UI-only follow-up, because G8.20 is still PARTIAL/BLOCKED and recovery logic is protected from incidental edits.

**Required owner/engineering decision:** decide whether to lock quantity/remove controls while recovery is pending, and add a regression test proving the persisted order payload cannot be visually confused with an editable cart. Do not clear, replace, or regenerate the pending operation key as part of a UI fix.

## Browser automation availability check

- The repository root has no `.github/workflows` directory on the reviewed branch.
- GitHub Actions query for `ui-development` returned zero workflow runs.
- A local Chromium executable is present in the isolated review runtime, but the repository could not be cloned into that runtime because outbound DNS resolution for `github.com` failed. No local copy of the exact branch source or its synthetic server fixture was available to load.
- Therefore no new real-browser screenshots, viewport measurements, interaction results, or print previews were produced in this follow-up. The Phase 4 browser matrix remains PARTIAL; no browser pass is claimed.
