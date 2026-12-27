
'use strict';
const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');

const viewports = [
  { width: 360, height: 800 }, { width: 390, height: 844 }, { width: 600, height: 900 },
  { width: 768, height: 1024 }, { width: 1024, height: 768 },
  { width: 1280, height: 800 }, { width: 1440, height: 900 }
];
const langs = ['ar', 'so', 'en'];
const evidence = path.resolve(__dirname, '../../../../reports/evidence/g8-phase-4');
fs.mkdirSync(evidence, { recursive: true });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('bs_pos_lang', 'en'));
});

async function waitForScrollSettled(page) {
  await page.evaluate(() => new Promise(resolve => {
    let last = window.scrollY, stable = 0, attempts = 0;
    const poll = () => {
      const current = window.scrollY;
      if (Math.abs(current - last) < 0.5) stable++;
      else { last = current; stable = 0; }
      if (stable >= 4 || attempts++ >= 80) return resolve();
      setTimeout(poll, 50);
    };
    poll();
  }));
}

for (const { width, height } of viewports) {
  for (const lang of langs) {
    test(`visual ${width}x${height}px ${lang}`, async ({ page }, testInfo) => {
      const errors = [];
      page.on('pageerror', e => errors.push('pageerror: ' + e.message));
      page.on('console', msg => { if (msg.type() === 'error') errors.push('console: ' + msg.text()); });
      await page.setViewportSize({ width, height });
      await page.goto('/POS.html');
      await expect(page.locator('#who')).toContainText('SYNTHETIC Cashier');
      await page.locator('#lang').selectOption(lang);
      await expect(page.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
      await expect(page.locator('#catalog .product')).toHaveCount(3);
      await expect(page.locator('#browseTitle')).toBeVisible();
      await expect(page.locator('#cartPanel')).toBeAttached();
      const layout = await page.evaluate(() => {
        const browse = document.querySelector('.browse').getBoundingClientRect();
        const cart = document.querySelector('.cart-panel').getBoundingClientRect();
        return {
          innerWidth: window.innerWidth,
          scrollWidth: document.documentElement.scrollWidth,
          browse: { x: browse.x, y: browse.y, right: browse.right, bottom: browse.bottom },
          cart: { x: cart.x, y: cart.y, right: cart.right, bottom: cart.bottom },
          compact: matchMedia('(max-width: 1023px)').matches,
          summaryVisible: !document.querySelector('#mobileSummary').hidden,
          toggleVisible: getComputedStyle(document.querySelector('#mobileCartToggle')).display !== 'none'
        };
      });
      expect(layout.innerWidth).toBe(width);
      expect(layout.scrollWidth, `horizontal overflow at ${width}px/${lang}`).toBeLessThanOrEqual(width);
      const productGeometry = await page.locator('#catalog .product').evaluateAll(cards => cards.map(card => {
        const box = card.getBoundingClientRect();
        const name = card.querySelector('strong').getBoundingClientRect();
        const price = card.querySelector('em').getBoundingClientRect();
        return {
          contained: name.left >= box.left - 1 && name.right <= box.right + 1 && price.left >= box.left - 1 && price.right <= box.right + 1,
          separated: name.bottom <= price.top + 1 || price.bottom <= name.top + 1
        };
      }));
      expect(productGeometry.every(x => x.contained && x.separated), `product text/price clipping or overlap at ${width}px/${lang}`).toBeTruthy();
      if (width <= 1023) {
        expect(layout.browse.y).toBeLessThan(layout.cart.y);
        expect(layout.summaryVisible).toBeTruthy();
        const undersizedButtons = await page.locator('button:visible').evaluateAll(buttons => buttons
          .map(button => ({ name: button.innerText || button.getAttribute('aria-label') || button.id, box: button.getBoundingClientRect() }))
          .filter(x => x.box.width < 40 || x.box.height < 40).map(x => x.name));
        expect(undersizedButtons, `touch target smaller than 40px at ${width}x${height}`).toEqual([]);
        await page.locator('#mobileCartToggle').click();
        await expect(page.locator('#cartPanel')).not.toHaveClass(/collapsed/);
        await page.locator('#mobileCartToggle').click();
        await expect(page.locator('#cartPanel')).toHaveClass(/collapsed/);
      } else {
        expect(layout.browse.right).toBeLessThanOrEqual(layout.cart.x + 1);
        expect(layout.summaryVisible).toBeFalsy();
      }
      await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-${width}x${height}-${lang}.png`) });
      await page.locator('#catalog .product').first().click();
      if (width <= 1023) {
        await page.locator('#mobileCartToggle').click();
        await waitForScrollSettled(page);
      }
      await expect(page.locator('#lines .cart-line')).toHaveCount(1);
      await page.locator('#lines input[type=number]').fill('2');
      await page.locator('#lines input[type=number]').press('Tab');
      await expect(page.locator('#cartCount')).toHaveText('2');
      const summary = await page.locator('#mobileSummary').boundingBox();
      if (width <= 1023) {
        expect(summary).not.toBeNull();
        await page.locator('#place').scrollIntoViewIfNeeded();
        // Move only far enough to clear the fixed summary, matching ordinary page scrolling.
        await page.evaluate(() => {
          const place = document.querySelector('#place').getBoundingClientRect();
          const summary = document.querySelector('#mobileSummary').getBoundingClientRect();
          const overlap = place.bottom - summary.top;
          if (overlap > 0) window.scrollTo({ top: window.scrollY + overlap + 12, behavior: 'instant' });
        });
        const cartControls = await page.evaluate(() => {
          const summary = document.querySelector('#mobileSummary').getBoundingClientRect();
          const total = document.querySelector('.total-row').getBoundingClientRect();
          const place = document.querySelector('#place').getBoundingClientRect();
          const intersects = rect => rect.left < summary.right && rect.right > summary.left && rect.top < summary.bottom && rect.bottom > summary.top;
          return {
            totalCovered: intersects(total), placeCovered: intersects(place), placeVisible: place.top >= 0 && place.bottom <= innerHeight,
            place: { top: place.top, bottom: place.bottom }, summary: { top: summary.top, bottom: summary.bottom }, scrollY,
            maxScroll: document.documentElement.scrollHeight - innerHeight
          };
        });
        expect(cartControls.totalCovered, `fixed summary covers total at ${width}px/${lang}`).toBeFalsy();
        expect(cartControls.placeCovered, `fixed summary covers checkout control at ${width}px/${lang}: ${JSON.stringify(cartControls)}`).toBeFalsy();
        expect(cartControls.placeVisible, `checkout control not visible at ${width}px/${lang}: ${JSON.stringify(cartControls)}`).toBeTruthy();
        await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
        const total = await page.locator('#mobileTotal').boundingBox();
        expect(total.y + total.height).toBeLessThanOrEqual(summary.y + summary.height + 1);
      }
      expect(errors, errors.join('\n')).toEqual([]);
    });
  }
}

test('synthetic interactions, history details, and print previews', async ({ page }, testInfo) => {
  const errors = [];
  const forbiddenMutations = [];
  const initialPrintLogs = await page.request.get('/__fixture__/stats').then(r => r.json()).then(v => v.printLogRequests);
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  page.on('request', req => {
    if (req.url().includes('/api/') && req.method() !== 'GET' &&
        !['/api/orders/history', '/api/print/log'].some(route => new URL(req.url()).pathname === route))
      forbiddenMutations.push(req.method() + ' ' + req.url());
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.addInitScript(() => { window.__printCalls = 0; window.print = () => { window.__printCalls++; }; });
  await page.goto('/POS.html');
  const search = page.locator('#search');
  await search.fill('Long Display');
  await expect(page.locator('#catalog .product')).toHaveCount(1);
  await search.fill('');
  await page.getByRole('button', { name: 'QA Meals' }).click();
  await expect(page.locator('#catalog .product')).toHaveCount(2);
  await page.locator('#catalog .product').first().click();
  await expect(page.locator('#lines .cart-line')).toHaveCount(1);
  const qty = page.locator('#lines input[type=number]');
  await qty.fill('3'); await qty.press('Tab');
  await expect(page.locator('#cartCount')).toHaveText('3');
  await qty.fill('1'); await qty.press('Tab');
  await expect(page.locator('#cartCount')).toHaveText('1');
  await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-interaction-cart-en.png`), fullPage: true });
  await page.locator('#lines .remove').click();
  await expect(page.locator('#lines .cart-line')).toHaveCount(0);
  await page.locator('#kind').selectOption('TAKEAWAY');
  await expect(page.locator('#kind')).toHaveValue('TAKEAWAY');
  await page.locator('#history [role="button"]').filter({ hasText: 'G8.20-SYNTHETIC-VERIFY-ORDER-001' }).click();
  await expect(page.locator('#paymentList button')).toHaveCount(0);
  const row = page.locator('#history [role="button"]').filter({ hasText: 'G8.20-SYNTHETIC-ORDER-001' });
  await row.click();
  await expect(page.locator('#selection')).toContainText('G8.20-SYNTHETIC-ORDER-001');
  await expect(page.locator('#selection')).toContainText('Delivered');
  for (const lang of langs) {
    await page.locator('#lang').selectOption(lang);
    await expect(page.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    await expect(page.locator('#selection')).not.toContainText('DELIVERED');
    await expect(page.locator('#selection')).not.toContainText('VERIFIED');
    await expect(page.locator('#payment')).toBeVisible();
    await expect(page.locator('#method')).toHaveAttribute('aria-label', /.+/);
    await page.evaluate(() => showError(new Error('Amount required')));
    await expect(page.locator('#message')).not.toBeEmpty();
    await expect(page.locator('#message')).not.toHaveText('Amount required');
    await expect(page.locator('#receipt')).toBeVisible();
    await expect(page.locator('#kitchenPrint')).toBeVisible();
    await expect(page.locator('#lastPrintKind option')).toHaveCount(3);
    const buttonLabel = await page.locator('#receipt').innerText();
    expect(buttonLabel.trim().length).toBeGreaterThan(2);
  }
  await page.locator('#lang').selectOption('ar');
  await page.locator('#receipt').click();
  await expect(page.locator('#ticketText')).toContainText('G8.20-SYNTHETIC-ORDER-001');
  await expect(page.locator('#ticketText')).toContainText('SYNTHETIC QA Tea');
  await page.emulateMedia({ media: 'print' });
  await expect(page.locator('#ticket')).toBeVisible();
  const printVisibility = await page.evaluate(() => ({
    ticket: getComputedStyle(document.querySelector('#ticket')).visibility,
    catalog: getComputedStyle(document.querySelector('#catalog')).visibility,
    text: document.querySelector('#ticketText').innerText
  }));
  expect(printVisibility.ticket).toBe('visible');
  expect(printVisibility.catalog).toBe('hidden');
  expect(printVisibility.text).toContain('G8.20-SYNTHETIC-ORDER-001');
  await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-receipt-print-preview.png`), fullPage: true });
  const pdf = await page.pdf({ printBackground: true });
  expect(pdf.byteLength).toBeGreaterThan(1000);
  await page.emulateMedia({ media: 'screen' });
  await page.locator('#kitchenPrint').click();
  await page.emulateMedia({ media: 'print' });
  const kitchenText = await page.locator('#ticketText').innerText();
  expect(kitchenText).toContain('G8.20-SYNTHETIC-ORDER-001');
  expect(kitchenText).toContain('SYNTHETIC QA Rice Platter');
  expect(kitchenText).not.toContain('13.75 USD');
  await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-kitchen-print-preview.png`), fullPage: true });
  expect(await page.evaluate(() => window.__printCalls)).toBe(2);
  const stats = await page.request.get('/__fixture__/stats').then(r => r.json());
  expect(forbiddenMutations, 'UI attempted a sale/payment/business mutation').toEqual([]);
  expect(stats.refusedMutations).toBe(0);
  expect(stats.printLogRequests).toBe(initialPrintLogs + 2);
  expect(errors, errors.join('\n')).toEqual([]);
});

test('kitchen test print failure requires a preceding request', async ({ request }) => {
  const orderId = 'G8.20-SYNTHETIC-KITCHEN-FAILURE-API-001';
  const ordinaryOrderId = 'G8.20-SYNTHETIC-ORDER-001';

  const postLog = (order_id, kind, outcome) =>
    request.post('/api/print/log', {
      data: { order_id, kind, outcome }
    });

  const getStats = async () =>
    (await request.get('/__fixture__/stats')).json();

  const before = await getStats();

  // 1. FAILED بدون REQUESTED سابق: يجب الرفض.
  expect((await postLog(orderId, 'KITCHEN_TEST', 'FAILED')).status()).toBe(400);

  // 2. تسجيل طلب المعاينة: يجب القبول.
  expect((await postLog(orderId, 'KITCHEN_TEST', 'REQUESTED')).status()).toBe(200);

  // 3. تسجيل الفشل بعد الطلب: يجب القبول.
  expect((await postLog(orderId, 'KITCHEN_TEST', 'FAILED')).status()).toBe(200);

  // 4. تكرار FAILED: يجب الرفض.
  expect((await postLog(orderId, 'KITCHEN_TEST', 'FAILED')).status()).toBe(400);

  // 5. فشل فاتورة العميل: يجب الرفض.
  expect((await postLog(ordinaryOrderId, 'RECEIPT', 'FAILED')).status()).toBe(400);

  const after = await getStats();

  expect(after.printLogRequests - before.printLogRequests).toBe(2);
  expect(after.kitchenTestPrintLogRequests - before.kitchenTestPrintLogRequests).toBe(1);
  expect(after.kitchenTestPrintFailureRequests - before.kitchenTestPrintFailureRequests).toBe(1);
  expect(after.refusedMutations).toBe(before.refusedMutations);
});

test('unpaid placed order allows isolated kitchen test preview only', async ({ page }, testInfo) => {
  const errors = [];
  const forbiddenMutations = [];
  const initialStats = await page.request.get('/__fixture__/stats').then(r => r.json());

  page.on('pageerror', e => errors.push(e.message));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  page.on('request', req => {
    if (req.url().includes('/api/') && req.method() !== 'GET' &&
        !['/api/orders/history', '/api/print/log'].some(route => new URL(req.url()).pathname === route)) {
      forbiddenMutations.push(req.method() + ' ' + req.url());
    }
  });

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.addInitScript(() => {
    window.__printCalls = 0;
    window.print = () => { window.__printCalls++; };
  });

  await page.goto('/POS.html');
  const orderId = 'G8.20-SYNTHETIC-KITCHEN-TEST-001';
  const orderRow = page.locator('#history [role="button"]').filter({ hasText: orderId });

  await expect(orderRow).toBeVisible();
  await orderRow.click();
  await expect(page.locator('#selection')).toContainText(orderId);
  await expect(page.locator('#kitchenPreview')).toBeVisible();
  await expect(page.locator('#kitchenPreview')).toBeEnabled();

  await page.locator('#kitchenPreview').click();

  const ticket = page.locator('#ticketText');
  await expect(ticket).toContainText('KITCHEN TEST PREVIEW — NOT A PREPARATION RELEASE');
  await expect(ticket).toContainText(orderId);
  await expect(ticket).toContainText('SYNTHETIC QA Tea');
  const ticketText = await ticket.innerText();
  expect(ticketText).not.toContain('USD');
  expect(ticketText).not.toContain('2.75');

  await expect(page.locator('#lastPrintKind')).toHaveValue('KITCHEN_TEST');
  expect(await page.evaluate(() => window.__printCalls)).toBe(1);

  await page.screenshot({
    path: path.join(evidence, `${testInfo.project.name}-kitchen-test-preview.png`),
    fullPage: true
  });

  const finalStats = await page.request.get('/__fixture__/stats').then(r => r.json());
  expect(finalStats.printLogRequests).toBe(initialStats.printLogRequests + 1);
  expect(finalStats.kitchenTestPrintLogRequests).toBe(initialStats.kitchenTestPrintLogRequests + 1);
  expect(finalStats.refusedMutations).toBe(0);
  expect(forbiddenMutations, 'UI attempted a sale/payment/business mutation').toEqual([]);
  expect(errors, errors.join('\n')).toEqual([]);
});

test('pending sale recovery restores the existing synthetic operation and keeps cart locked', async ({ context }, testInfo) => {
  const recoveryPage = await context.newPage();
  const errors = [];
  const initialOperationLookups = await recoveryPage.request.get('/__fixture__/stats').then(r => r.json()).then(v => v.operationLookups || 0);
  recoveryPage.on('pageerror', e => errors.push(e.message));
  recoveryPage.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await recoveryPage.setViewportSize({ width: 390, height: 844 });
  const pending = {
    version: 1,
    type: 'checkout',
    orderKey: 'G8.20-SYNTHETIC-IDEMPOTENCY-001',
    orderPayload: {
      idem: 'G8.20-SYNTHETIC-IDEMPOTENCY-001', kind: 'DINE_IN', shift: 'SHIFT-G8-PH4-SYNTHETIC',
      status: 'PLACED', catalog_hash: 'SYNTHETIC-CATALOG-ONLY', lines: [{ sku: 'SYN-QA-TEA', qty: 1 }]
    },
    orderId: 'G8.20-SYNTHETIC-ORDER-001',
    paymentKey: 'G8.20-SYNTHETIC-PAYMENTKEY-001',
    amountCents: 1375, method: 'Cash', phase: 'PAYMENT_PENDING', createdAt: '2026-12-15T12:00:00+03:00'
  };
  await recoveryPage.addInitScript(value => {
    localStorage.setItem('bs_pos_pending_sale_v1', JSON.stringify(value));
    localStorage.setItem('bs_pos_lang', 'en');
  }, pending);
  await recoveryPage.goto('/POS.html');
  await recoveryPage.locator('#mobileCartToggle').click();
  await expect(recoveryPage.locator('#recoveryPanel')).toBeVisible();
  await expect(recoveryPage.locator('#lines .cart-line')).toHaveCount(1);
  await expect(recoveryPage.locator('#lines input[type=number]')).toBeDisabled();
  await expect(recoveryPage.locator('#lines .remove')).toBeDisabled();
  await expect(recoveryPage.locator('#catalog .product').first()).toBeDisabled();
  await expect(recoveryPage.locator('#place')).toBeDisabled();
  await expect(recoveryPage.locator('#hold')).toBeDisabled();
  const before = await recoveryPage.evaluate(() => JSON.parse(localStorage.getItem('bs_pos_pending_sale_v1')));
  expect(before.orderKey).toBe(pending.orderKey);
  expect(before.paymentKey).toBe(pending.paymentKey);
  expect(JSON.stringify(before)).not.toMatch(/payer|reference|evidence/i);
  await recoveryPage.reload();
  await recoveryPage.locator('#mobileCartToggle').click();
  await expect(recoveryPage.locator('#recoveryPanel')).toBeVisible();
  await expect(recoveryPage.locator('#lines input[type=number]')).toBeDisabled();
  const recoveryLabels = [];
  for (const lang of langs) {
    await recoveryPage.locator('#lang').selectOption(lang);
    await expect(recoveryPage.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    const title = await recoveryPage.locator('#recoveryTitle').innerText();
    const button = await recoveryPage.locator('#restorePrevious').innerText();
    expect(title.trim().length).toBeGreaterThan(2);
    expect(button.trim().length).toBeGreaterThan(2);
    recoveryLabels.push(title + '|' + button);
  }
  expect(new Set(recoveryLabels).size).toBe(3);
  await recoveryPage.locator('#lang').selectOption('en');
  await recoveryPage.locator('#restorePrevious').click();
  await expect(recoveryPage.locator('#recoveryPanel')).toBeHidden();
  await expect(recoveryPage.locator('#message')).toContainText('Sale complete');
  expect(await recoveryPage.evaluate(() => localStorage.getItem('bs_pos_pending_sale_v1'))).toBeNull();
  const stats = await recoveryPage.request.get('/__fixture__/stats').then(r => r.json());
  expect(stats.operationLookups).toBe(initialOperationLookups + 1);
  expect(stats.refusedMutations).toBe(0);
  expect(errors, errors.join('\n')).toEqual([]);
  await recoveryPage.screenshot({ path: path.join(evidence, `${testInfo.project.name}-browser-recovery-complete.png`), fullPage: true });
  await recoveryPage.close();
});

test('home and kitchen navigation plus manager verification labels stay localized', async ({ page }, testInfo) => {
  const errors = [];
  const forbiddenMutations = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  page.on('request', req => {
    if (req.url().includes('/api/') && req.method() !== 'GET' &&
        !['/api/orders/history'].some(route => new URL(req.url()).pathname === route))
      forbiddenMutations.push(req.method() + ' ' + req.url());
  });
  await page.goto('/POS.html');
  await page.locator('a[href="BabaSultan_Home.html"]').first().click();
  await expect(page).toHaveURL(/BabaSultan_Home\.html$/);
  await expect(page.locator('#private')).toBeVisible();
  for (const lang of langs) {
    await page.locator('#lang').selectOption(lang);
    await expect(page.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    await expect(page.locator('a[href="POS.html"]')).toBeVisible();
    await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-home-${lang}.png`), fullPage: true });
  }
  await page.locator('a[href="POS.html"]').click();
  await expect(page.locator('#who')).toContainText('SYNTHETIC Cashier');
  await page.locator('a[href="Kitchen_Mode.html"]').click();
  await expect(page).toHaveURL(/Kitchen_Mode\.html$/);
  for (const lang of langs) {
    await page.locator('#lang').selectOption(lang);
    await expect(page.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    await expect(page.locator('h1')).toBeVisible();
    await expect(page.locator('[data-key="disabled"]')).toBeVisible();
    await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-kitchen-mode-${lang}.png`), fullPage: true });
  }
  const managerPage = await page.context().newPage();
  managerPage.on('pageerror', e => errors.push(e.message));
  managerPage.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await managerPage.goto('/POS.html?uatRole=Manager');
  await expect(managerPage.locator('#who')).toContainText('Manager');
  await managerPage.locator('#history [role="button"]').filter({ hasText: 'G8.20-SYNTHETIC-VERIFY-ORDER-001' }).click();
  await expect(managerPage.locator('#paymentList button')).toHaveCount(2);
  const localizedLabels = [];
  for (const lang of langs) {
    await managerPage.locator('#lang').selectOption(lang);
    await expect(managerPage.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    const labels = await managerPage.locator('#paymentList button').allInnerTexts();
    expect(labels).toHaveLength(2);
    expect(labels.every(x => x.trim().length > 2)).toBeTruthy();
    localizedLabels.push(labels.join('|'));
  }
  expect(new Set(localizedLabels).size).toBe(3);
  await managerPage.screenshot({ path: path.join(evidence, `${testInfo.project.name}-manager-payment-review-ar.png`), fullPage: true });
  const stats = await page.request.get('/__fixture__/stats').then(r => r.json());
  expect(stats.refusedMutations).toBe(0);
  expect(forbiddenMutations).toEqual([]);
  expect(errors, errors.join('\n')).toEqual([]);
  await managerPage.close();
});
