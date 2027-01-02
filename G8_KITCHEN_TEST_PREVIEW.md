# G8 Kitchen Test Preview — 2026-12-26

## Purpose

Allow a cashier to print a test-only kitchen layout for an unpaid PLACED order so that the customer receipt and kitchen ticket layouts can be inspected separately without fabricating payment or releasing food for preparation.

## Implemented boundary

- The preview control is shown only when the authenticated POS session reports mode=test.
- The selected order must be PLACED; the preview does not require payment verification.
- The print event is recorded as KITCHEN_TEST, distinct from a real KITCHEN print event.
- The page is watermarked: KITCHEN TEST PREVIEW — NOT A PREPARATION RELEASE.
- The preview contains order identity, time, order type, shift, item names and quantities; it omits prices and payment details.
- The API rejects KITCHEN_TEST in clean mode and rejects preview requests for any order not in PLACED.
- The operation does not change order/payment state, verify money, reserve ingredients, create preparation usage, or authorize staff to prepare the order.
- The existing real kitchen send/print guards remain unchanged: full payment verification and preparation state are still required.

## Files changed

- engineering/g7/local_core.py
- test/POS.html
- clean/POS.html
- engineering/g8/test_print_audit.py
- engineering/g7/test_pos_ui.cjs
- KITCHEN_WORKFLOW.md

## Validation status

Regression tests were extended to assert that an unpaid placed order can create a KITCHEN_TEST print event without leaving PLACED, and that the API refuses this event outside test mode. The POS DOM test checks that the preview opens the print dialog while the order remains PLACED.

**Execution status: NOT RUN in this environment.** A fresh local checkout could not be obtained because GitHub network access was unavailable. No passing test result, browser print-dialog result, Save-as-PDF result, or physical printer result is claimed. Run the documented local regression commands and then repeat Chrome/Edge Save as PDF UAT before changing any gate status.

## Release boundary

This is a test-only feature on an isolated engineering branch. It does not close G8.20, approve G8.21, or authorize live restaurant operation.