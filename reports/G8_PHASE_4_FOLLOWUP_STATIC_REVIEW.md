# G8 Phase 4 — Follow-up Static Review

**Result: RECOVERY CART LOCK PATCH COMMITTED AND NODE REGRESSION TEST PASS; VISUAL ACCEPTANCE REMAINS PARTIAL**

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

**Status: PATCH COMMITTED — NODE REGRESSION TEST PASS (USER-RUN EVIDENCE)**

The recovery UI now disables each cart quantity input and remove button whenever `pendingSale` exists. Their event handlers also return immediately while recovery is pending, preventing stale or programmatically dispatched UI events from mutating the in-memory cart. The existing product-add buttons remain disabled as before.

The patch is limited to the cart rendering and its event handlers in `test/POS.html`. It does not modify `pendingSale.orderPayload`, order/payment idempotency keys, API calls, recovery sequencing, or server-side behavior.

A regression assertion was added to `engineering/g8/test_transaction_ui.cjs`: after reloading with a persisted pending sale, it checks that quantity/remove controls are disabled, simulates direct handler calls, and asserts both the persisted payload and visible cart remain unchanged before recovery is resumed.

**Execution status (updated 2026-12-15): PASS — user executed the test from a fresh Codespaces checkout of `ui-development`.** The user provided terminal evidence showing branch `ui-development`, HEAD `65d6160764611dc237ad8fc2fd5506afd62e494b`, clean `git status --short` (no output), and command `node engineering/g8/test_transaction_ui.cjs` returning `G8.20 POS DOM recovery PASS`. The output explicitly covers lost order response, reload restore, stable order/payment UUIDs, no duplicate records, new-sale isolation, manual-payment recovery, and exclusion of payer/evidence from localStorage. This validates the recovery-cart regression assertions in the exact commit containing the patch. It is a user-provided Codespaces execution result; this assistant did not execute the command in that Codespaces session. Browser/hardware UAT is explicitly not covered by the test output. The patch does not clear, replace, or regenerate any pending operation key.

## Browser automation availability check

- The repository root has no `.github/workflows` directory on the reviewed branch.
- GitHub Actions query for `ui-development` returned zero workflow runs.
- A local Chromium executable is present in the isolated review runtime, but the repository could not be cloned into that runtime because outbound DNS resolution for `github.com` failed. No local copy of the exact branch source or its synthetic server fixture was available to load.
- Therefore no new real-browser screenshots, viewport measurements, interaction results, or print previews were produced in this follow-up. The Phase 4 browser matrix remains PARTIAL; no browser pass is claimed.


## User-provided Codespaces regression execution evidence

- Branch: `ui-development`
- HEAD: `65d6160764611dc237ad8fc2fd5506afd62e494b`
- Working tree: clean (the `git status --short` command returned no entries)
- Command: `node engineering/g8/test_transaction_ui.cjs`
- Result: **PASS** — exact terminal output: `G8.20 POS DOM recovery PASS: lost order response, reload restore, stable order/payment UUIDs, no duplicate records, new sale isolation, manual payment recovery, no payer/evidence in localStorage. Browser/hardware UAT not covered.`
- Scope: synthetic Node/DOM recovery regression only. This confirms the recovery-cart lock assertions and transaction recovery scenarios in the tested commit. It does not satisfy real-browser viewport/language/interaction checks, print preview, or physical printer/hardware acceptance.
- The earlier environment limitation about this assistant's isolated runtime remains true, but is superseded for test execution by the user's successful Codespaces run above.


## Static UI contract test extension — 2026-12-15

A further test-only change was committed on `ui-development`:

- Commit: `2d18ff8e1b1d4a01a673604b33f8ab0206e859ae`
- File changed: `engineering/g8/test_transaction_ui.cjs` only.
- Added assertions for all HTML `data-key` values being present in Arabic, Somali, and English dictionaries; matching recovery-message keys across all three languages; unique HTML IDs; the pending-recovery cart lock; exactly one explicit `window.print()` invocation; and the expected desktop/mobile layout and responsive breakpoints.
- The updated test file passed a JavaScript syntax parse during repository review. **The full Node test has not yet been executed against this new commit**, so these added assertions are committed but execution-pending.
- These checks validate source contracts only. They do not replace the seven-width real-browser matrix, visual language review, interaction tests, print previews, or physical printer test.

The current branch remains `ui-development`. Phase 4 visual acceptance remains **PARTIAL**; G8.20 remains open; no G8.21, merge, deployment, or production approval is authorized.


- Follow-up commit: `3986aa959798b065e5ada8bbc6111fe82aee0974` makes the cross-language recovery-key parity assertion compare serialized values, avoiding cross-realm array-prototype differences in the VM test harness. The test remains execution-pending on this latest commit.


## Codespaces execution finding — desktop layout assertion

The user ran the updated Node test on `ui-development` after pulling commit `bbd373e06dd947bf9923f52cb8ee88f572a61cdc`. Recovery scenarios ran through to the static contract checks, where the test failed at the desktop products-left/cart-right assertion.

Review confirmed this was a **test assertion defect, not a POS layout defect**: the source correctly declares `.cart-panel{grid-column:2;grid-row:1;position:sticky;top:14px}`, while the assertion incorrectly expected the closing brace immediately after `grid-row:1`. The assertion has been corrected to accept the required declarations followed by additional CSS declarations.

- Fix commit: `187ee1827f9f1cc5d28471064499c717f2c86237`
- File changed: `engineering/g8/test_transaction_ui.cjs` only.
- POS source `test/POS.html` was not changed.
- The complete Node test must be rerun on this new commit. Until then, the test result is **execution pending**.
- This fix does not establish real-browser acceptance; Phase 4 remains PARTIAL, G8.20 remains open, and G8.21 is not authorized.


## User-provided Codespaces rerun after desktop assertion fix

- Branch: `ui-development`
- Updated branch HEAD: `b0cf2e30f38a189dad89f8775209f0fc7646f002`
- Working tree: clean; the user ran `git status --short` and no status entries were present.
- Command: `node engineering/g8/test_transaction_ui.cjs`
- Result: **PASS** — exact output: `G8.20 POS DOM recovery PASS: lost order response, reload restore, stable order/payment UUIDs, no duplicate records, new sale isolation, manual payment recovery, no payer/evidence in localStorage. Browser/hardware UAT not covered.`
- This confirms the recovery scenarios and added static UI contract assertions now pass on the branch after the desktop CSS assertion correction.
- Scope remains synthetic Node/DOM plus source-contract checks. It does not prove real-browser rendering at the seven target widths, language appearance, interactive browser behavior, receipt/kitchen print previews, or physical printer operation.
- Phase 4 visual acceptance remains **PARTIAL**; G8.20 remains open; G8.21, merge, deployment, and production use remain unauthorized.
