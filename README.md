# Baba Sultan POS G8 — Development Snapshot

This private repository is a source snapshot for review and POS G8 development. The application files were copied from the local G8.20 transaction-reliability candidate on 2026-12-14. Application and backend files are copied byte-for-byte; this baseline commit does not implement UI or backend changes.

## Acceptance status

G8.20 operational acceptance remains BLOCKED. The G8.20.09 browser-recovery scenario did not reach a committed order, and G8.20.10/G8.20.11 fixture preparation remains blocked because the available V8 workbook is protected and its reporting period ends before the current test date. This repository must not be treated as restaurant acceptance or production approval.

## Layout

- test/ — test-mode POS, home, kitchen, synchronization, and time-clock pages.
- clean/ — clean-mode page sources only.
- engineering/g7/ — local Python backend and G7 tests.
- engineering/g8/ — G8 reliability and print tests.
- engineering/ — test and audit source scripts.
- Root Markdown files — architecture, data contracts, gates, changelogs, workflows, and acceptance notes.

## Local execution

Use a separately approved synthetic V8 workbook and a runtime directory outside this repository. START_LOCAL.py supports --mode, --data-dir, and --port; the default data directory is adjacent to the source and should not be used for isolated acceptance.

Example after supplying the approved test workbook and preparing a test database:

    py -3 START_LOCAL.py --mode test --data-dir C:\Users\momoa\AppData\Local\Temp\BabaSultan_G8_Runtime --port 64839 --no-browser

The HTML application is served from the selected mode folder in this source snapshot. The test V8 workbook and all other spreadsheets are intentionally absent. Do not use a restaurant workbook or production runtime.

## Dependencies

The core local backend uses Python standard-library modules and SQLite. Optional engineering scripts/tests import openpyxl, lxml, and Playwright. Browser-facing .cjs tests require Node.js; their browser automation package/runtime is not pinned in this source snapshot. The source contains no requirements.txt, pyproject.toml, package.json, or lockfile, so dependency versions are not asserted here.

Tests that expect omitted workbooks, JSON fixtures, or QA result files need approved synthetic replacements before they can run. No test or acceptance result is implied by this snapshot.

## Exclusions

All .xlsx, .xlsm, and .xls files were excluded, including both payroll workbooks, V8 workbooks, and QA workbook fixtures. All JSON data/fixtures, text run logs/hash dumps, QA result files, prior report-output directory, Python bytecode, and archived G8_20_BASELINE / regression_g64 snapshots were excluded. engineering/g7/test_g7.py was excluded because it contains a phone-like payer value in a payment test fixture. Workbook-maintenance scripts that can alter workbook files were also excluded.

.gitignore excludes local runtime databases, backups, logs, secrets, workbooks, and generated QA data. Verify any future test fixture is synthetic and safe before adding it.