
'use strict';

// Local synthetic fixture only. Binds loopback, serves the checked-in POS UI,
// returns synthetic data, and refuses all sale/payment/business mutations.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '../../..');
const pageFile = path.join(root, 'test', 'POS.html');
const staticPages = {
  '/POS.html': pageFile,
  '/BabaSultan_Home.html': path.join(root, 'test', 'BabaSultan_Home.html'),
  '/Kitchen_Mode.html': path.join(root, 'test', 'Kitchen_Mode.html')
};
const port = Number(process.env.PORT || 4177);
const syntheticOrder = {
  id: 'G8.20-SYNTHETIC-ORDER-001', status: 'DELIVERED', payment_state: 'VERIFIED',
  sync_state: 'SYNCED', cashier: 'SYNTHETIC-CASHIER-001', shift: 'SHIFT-G8-PH4-SYNTHETIC',
  kind: 'DINE_IN', created: '2026-12-15T12:00:00+03:00', total_cents: 1375,
  remaining_cents: 0, idem: 'G8.20-SYNTHETIC-IDEMPOTENCY-001', catalog_hash: 'SYNTHETIC-CATALOG',
  lines: [
    { id: 'G8.20-SYNTHETIC-LINE-001', sku: 'SYN-QA-TEA', name: 'SYNTHETIC QA Tea', qty: 1, price_cents: 275 },
    { id: 'G8.20-SYNTHETIC-LINE-002', sku: 'SYN-QA-RICE', name: 'SYNTHETIC QA Rice Platter', qty: 1, price_cents: 1100 }
  ], payments: [{
    id: 'G8.20-SYNTHETIC-PAYMENT-001', idem: 'G8.20-SYNTHETIC-PAYMENTKEY-001',
    method: 'Cash', amount_cents: 1375, state: 'VERIFIED'
  }]
};
const syntheticVerifyOrder = {
  id: 'G8.20-SYNTHETIC-VERIFY-ORDER-001', status: 'PLACED', payment_state: 'PARTIAL',
  sync_state: 'SYNCED', cashier: 'SYNTHETIC-CASHIER-001', shift: 'SHIFT-G8-PH4-SYNTHETIC',
  kind: 'DINE_IN', created: '2026-12-15T12:05:00+03:00', total_cents: 1375,
  remaining_cents: 875, idem: 'G8.20-SYNTHETIC-VERIFY-IDEMPOTENCY-001', catalog_hash: 'SYNTHETIC-CATALOG',
  lines: [productsLine('SYN-QA-TEA', 'SYNTHETIC QA Tea', 1, 275)],
  payments: [{ id: 'G8.20-SYNTHETIC-RECORDED-PAYMENT-001', idem: 'G8.20-SYNTHETIC-RECORDED-KEY-001', method: 'Cash', amount_cents: 500, state: 'RECORDED' }]
};
function productsLine(sku, name, qty, price_cents) {
  return { id: 'G8.20-SYNTHETIC-LINE-' + sku, sku, name, qty, price_cents };
}
const syntheticKitchenPreviewOrder = {
  id: 'G8.20-SYNTHETIC-KITCHEN-TEST-001', status: 'PLACED', payment_state: 'UNPAID',
  sync_state: 'SYNCED', cashier: 'SYNTHETIC-CASHIER-001', shift: 'SHIFT-G8-PH4-SYNTHETIC',
  kind: 'DINE_IN', created: '2026-12-15T12:10:00+03:00', total_cents: 275,
  remaining_cents: 275, idem: 'G8.20-SYNTHETIC-KITCHEN-TEST-IDEM-001',
  catalog_hash: 'SYNTHETIC-CATALOG',
  lines: [productsLine('SYN-QA-TEA', 'SYNTHETIC QA Tea', 1, 275)],
  payments: []
};

const syntheticKitchenFailureApiOrderId =
  'G8.20-SYNTHETIC-KITCHEN-FAILURE-API-001';

const syntheticOrders = [syntheticOrder, syntheticVerifyOrder, syntheticKitchenPreviewOrder];
const products = [
  { sku: 'SYN-QA-TEA', name: 'SYNTHETIC QA Tea', category: 'QA Beverages', price_cents: 275 },
  { sku: 'SYN-QA-RICE', name: 'SYNTHETIC QA Rice Platter', category: 'QA Meals', price_cents: 1100 },
  { sku: 'SYN-QA-LONG', name: 'SYNTHETIC QA Long Display Name Product For Responsive Layout', category: 'QA Meals', price_cents: 9999 }
];
const stats = { requests: [], refusedMutations: 0, printLogRequests: 0, kitchenTestPrintLogRequests: 0, kitchenTestPrintFailureRequests: 0 };
const kitchenTestPrintRequests = new Set();

function send(res, status, value, type = 'application/json; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' });
  res.end(type.startsWith('application/json') ? JSON.stringify(value) : value);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://127.0.0.1');
  stats.requests.push({ method: req.method, path: url.pathname });

  if (url.pathname === '/__fixture__/stats') return send(res, 200, stats);
  if (url.pathname === '/favicon.ico') { res.writeHead(204); return res.end(); }

  if (url.pathname === '/' || staticPages[url.pathname]) {
    try {
      return send(res, 200, fs.readFileSync(staticPages[url.pathname] || pageFile), 'text/html; charset=utf-8');
    } catch {
      return send(res, 500, { error: 'Unable to read test/POS.html' });
    }
  }

  if (!url.pathname.startsWith('/api/')) return send(res, 404, { error: 'Synthetic fixture route not found' });

  if (req.method === 'POST' && url.pathname === '/api/orders/history') {
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', () => {
      try {
        JSON.parse(body || '{}');
      } catch {
        return send(res, 400, { error: 'Invalid synthetic history query' });
      }
      return send(res, 200, {
        orders: syntheticOrders,
        total_count: syntheticOrders.length,
        gross_cents: 2750,
        verified_cents: 1375,
        cancelled_count: 0,
        has_more: false
      });
    });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/api/print/log') {
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', () => {
      try {
        const event = JSON.parse(body || '{}');

        const ordinaryPrint = event.order_id === syntheticOrder.id &&
          ['RECEIPT', 'KITCHEN'].includes(event.kind);

        const kitchenTestPrint = [
          syntheticKitchenPreviewOrder.id,
          syntheticKitchenFailureApiOrderId
        ].includes(event.order_id) && event.kind === 'KITCHEN_TEST';

        const validOutcome = ordinaryPrint
          ? event.outcome === 'REQUESTED'
          : event.outcome === 'REQUESTED' ||
            (event.outcome === 'FAILED' && kitchenTestPrintRequests.has(event.order_id));

        if ((!ordinaryPrint && !kitchenTestPrint) || !validOutcome) {
          return send(res, 400, { error: 'Print log request did not match synthetic fixture' });
        }

        stats.printLogRequests++;

        if (kitchenTestPrint && event.outcome === 'REQUESTED') {
          kitchenTestPrintRequests.add(event.order_id);
          stats.kitchenTestPrintLogRequests++;
        } else if (kitchenTestPrint && event.outcome === 'FAILED') {
          kitchenTestPrintRequests.delete(event.order_id);
          stats.kitchenTestPrintFailureRequests++;
        }

        return send(res, 200, { id: `SYNTHETIC-PRINT-${stats.printLogRequests}` });
      } catch {
        return send(res, 400, { error: 'Invalid synthetic print log' });
      }
    });
    return;
  }

  if (req.method === 'GET' && url.pathname.startsWith('/api/operations/')) {
    const idem = decodeURIComponent(url.pathname.slice('/api/operations/'.length));
    stats.operationLookups = (stats.operationLookups || 0) + 1;

    if (idem !== syntheticOrder.idem) {
      return send(res, 200, {
        found: false,
        idem,
        state: 'NOT_FOUND',
        lifecycle: [],
        next_action: 'RETRY_SAME_KEY'
      });
    }

    return send(res, 200, {
      found: true,
      idem,
      state: 'PAYMENT_APPROVED',
      lifecycle: ['ORDER_CREATED', 'PAYMENT_APPROVED'],
      next_action: 'NONE',
      order: syntheticOrder
    });
  }

  if (req.method !== 'GET') {
    stats.refusedMutations++;
    return send(res, 403, { error: 'Synthetic UAT fixture refuses all application mutations' });
  }

  switch (url.pathname) {
    case '/api/me': {
      let elevatedFixtureRole = false;
      try {
        elevatedFixtureRole = new URL(req.headers.referer).searchParams.get('uatRole') === 'Manager';
      } catch {}
      return send(res, 200, {
        id: 'SYNTHETIC-CASHIER-001',
        name: 'SYNTHETIC Cashier',
        role: elevatedFixtureRole ? 'Manager' : 'Cashier',
        mode: 'test'
      });
    }
    case '/api/bootstrap':
      return send(res, 200, { needs_owner: false });
    case '/api/catalog':
      return send(res, 200, { products, catalog_hash: 'SYNTHETIC-CATALOG-ONLY' });
    case '/api/pos/methods':
      return send(res, 200, { methods: ['Cash', 'EVC Plus'] });
    case '/api/orders/history':
      return send(res, 200, {
        orders: syntheticOrders,
        total_count: syntheticOrders.length,
        gross_cents: 2750,
        verified_cents: 1375,
        cancelled_count: 0,
        has_more: false
      });
    case '/api/orders':
      return send(res, 200, { orders: syntheticOrders });
    case '/api/settings':
      return send(res, 200, {
        all_methods: ['Cash', 'EVC Plus'],
        enabled_methods: ['Cash', 'EVC Plus']
      });
    default:
      return send(res, 404, { error: 'Synthetic fixture has no route for ' + url.pathname });
  }
});

server.listen(port, '127.0.0.1', () => {
  process.stdout.write(`Synthetic G8 UAT fixture listening on http://127.0.0.1:${port}\n`);
});

process.on('SIGINT', () => server.close(() => process.exit(0)));
process.on('SIGTERM', () => server.close(() => process.exit(0)));
