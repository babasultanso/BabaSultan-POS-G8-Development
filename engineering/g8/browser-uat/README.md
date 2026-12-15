# G8 POS browser UAT fixture

Repeatable browser acceptance tests for `test/POS.html`. The fixture uses only explicitly synthetic products, cashier, shift, and order data. It binds to `127.0.0.1:4177`; it does not use SQLite, Excel, production services, or payment gateways. The fixture refuses every application write except its synthetic order-history query and in-memory synthetic print log.

## Run in Codespaces or another Linux development environment

Requirements: Node.js 20 or newer.

```sh
cd engineering/g8/browser-uat
npm ci
npx playwright install --with-deps chromium
npm test
```

The Linux configuration runs the installed Playwright Chromium build. On Windows, the configuration selects installed Google Chrome and Microsoft Edge channels. To choose specific installed channels, set `G8_UAT_BROWSERS` to a comma-separated list (`chrome,msedge` on Windows or `chromium` where Playwright Chromium is installed).

The tests save actual browser screenshots and the Playwright JSON result under `reports/evidence/g8-phase-4/`. Viewport screenshots include the requested width and height in each filename. The fixture serves the current repository copy of `test/POS.html`, so record the tested Git HEAD with the run.

## Scope limits

The UAT suite never confirms a sale, records a payment, changes order state, or sends an external request. `window.print()` is intercepted only to test the page's print-media rendering and create a browser PDF; it does not open a native OS print dialog or contact a printer. This fixture does not constitute restaurant acceptance or close G8.20.
