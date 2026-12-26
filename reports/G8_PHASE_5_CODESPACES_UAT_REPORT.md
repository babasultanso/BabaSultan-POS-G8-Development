# G8 Phase 5 — Codespaces Chromium UAT

## Scope
Browser UAT was run by the user in a detached temporary worktree on GitHub Codespaces. The terminal transcript and archived Playwright JSON are user-supplied evidence; this run has not been independently reproduced by a separate runner.

## Result
- Tested application commit: `3bae505badc7351a3fcedbc6e35505e3fcd98ae3`
- Evidence archive commit: `4b79ebd9ea81e3fa907c3cb95a296588c322c12c`
- Branch: `ui-development`
- Node.js: `v24.22.2`
- Playwright: `1.66.0`
- Browser project: Chromium (headless)
- Playwright JSON: 24 expected, 0 unexpected, 0 skipped, 0 flaky; duration 31.0 seconds.
- 21 visual viewport/language cases: seven viewport sizes × Arabic, Somali and English.
- Three interaction cases: synthetic interactions/history/print previews; pending-sale recovery; home/kitchen navigation and localized manager verification labels.
- The archived `test.log` agrees with the archived JSON on the 24 passing tests.

## Evidence archive audit
The following are now preserved under `reports/evidence/g8-phase-5-codespaces/`:
- `playwright-results.json`: actual Playwright JSON for the Codespaces run, with a start time of 2026-12-26T11:08:05Z and 24 passing tests.
- `test.log`: matching terminal test output.
- 97 PNG files were copied from the pre-existing `reports/evidence/g8-phase-4/` directory. Their names include Chrome, Chromium, and MS Edge captures and two files explicitly labelled as being from before a contrast fix. They are retained as historical reference only; their presence in the Phase 5 folder does NOT establish that they were captured during the Phase 5 Codespaces run. Do not count them as Phase 5 screenshots or as fresh Phase 5 visual proof.

The JSON reporter path in its embedded configuration still names the old `g8-phase-4` directory. This is a path/configuration label, not evidence that the archived JSON is from Phase 4: its timestamp, 24 test cases and matching terminal log identify it as the supplied Phase 5 Codespaces run.

## Limitations and open acceptance items
- The automated run is headless Chromium only. It does not establish native print-dialog behavior or physical printer output.
- The run used a synthetic fixture server and synthetic test data; it is not live POS/payment acceptance.
- The archived PNGs are historical Phase 4 carryover, not verified Phase 5 captures.
- The original Codespaces test transcript was supplied by the user; the archive was checked for internal consistency, not independently rerun here.
- No physical printer, paper size, printer driver, cash-drawer kick, or real receipt/kitchen-ticket output has been evidenced in this phase.

## Status
- Codespaces automated Chromium UAT: **PASS (user-supplied transcript corroborated by archived JSON and log).**
- Phase 5 evidence archive: **PARTIAL** — JSON and log are preserved; PNGs are historical Phase 4 carryover and must not be represented as new Phase 5 captures.
- G8.20 overall closure: **NOT APPROVED** pending genuine Phase 5 visual evidence if required by the acceptance checklist, plus native print-dialog and physical-printer acceptance.
- No application source changes, merge to `main`, deployment, live transactions, or Phase G8.21 work are authorized by this report.

## Repository review notes
- Branches visible during review: `main`, `ui-development`, `g8-reliability`.
- A root `AGENTS.md` was not found at `ui-development`; repository-specific agent instructions therefore could not be verified from that path.
- No push-triggered GitHub Actions workflow run was returned for evidence commit `4b79ebd`. This does not invalidate the user-run Codespaces test, but no CI result is claimed.
