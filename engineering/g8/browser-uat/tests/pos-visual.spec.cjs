'use strict';
const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');

const widths = [360, 390, 600, 768, 1024, 1280, 1440];
const langs = ['ar', 'so', 'en'];
const evidence = path.resolve(__dirname, '../../../../reports/evidence/g8-phase-4-automated');
fs.mkdirSync(evidence, { recursive: true });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('bs_pos_lang', 'en'));
});

for (const width of widths) {
  for (const lang of langs) {
    test(`visual ${width}px ${lang}`, async ({ page }, testInfo) => {
      const errors = [];
      page.on('pageerror', e => errors.push('pageerror: ' + e.message));
      page.on('console', msg => { if (msg.type() === 'error') errors.push('console: ' + msg.text()); });
      await page.setViewportSize({ width, height: 900 });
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
        await page.locator('#mobileCartToggle').click();
        await expect(page.locator('#cartPanel')).not.toHaveClass(/collapsed/);
        await page.locator('#mobileCartToggle').click();
        await expect(page.locator('#cartPanel')).toHaveClass(/collapsed/);
      } else {
        expect(layout.browse.right).toBeLessThanOrEqual(layout.cart.x + 1);
        expect(layout.summaryVisible).toBeFalsy();
      }
      await page.locator('#catalog .product').first().click();
      if (width <= 1023) {
        await page.locator('#mobileCartToggle').click();
      }
      await expect(page.locator('#lines .cart-line')).toHaveCount(1);
      await page.locator('#lines input[type=number]').fill('2');
      await page.locator('#lines input[type=number]').press('Tab');
      await expect(page.locator('#cartCount')).toHaveText('2');
      const summary = await page.locator('#mobileSummary').boundingBox();
      if (width <= 1023) {
        expect(summary).not.toBeNull();
        await page.locator('#place').scrollIntoViewIfNeeded();
        // Scroll past the fixed summary's occlusion zone to verify checkout remains reachable.
        await page.evaluate(() => window.scrollBy(0, 160));
        const cartControls = await page.evaluate(() => {
          const summary = document.querySelector('#mobileSummary').getBoundingClientRect();
          const total = document.querySelector('.total-row').getBoundingClientRect();
          const place = document.querySelector('#place').getBoundingClientRect();
          const intersects = rect => rect.left < summary.right && rect.right > summary.left && rect.top < summary.bottom && rect.bottom > summary.top;
          return { totalCovered: intersects(total), placeCovered: intersects(place), placeVisible: place.top >= 0 && place.bottom <= innerHeight };
        });
        expect(cartControls.totalCovered, `fixed summary covers total at ${width}px/${lang}`).toBeFalsy();
        expect(cartControls.placeCovered, `fixed summary covers checkout control at ${width}px/${lang}`).toBeFalsy();
        expect(cartControls.placeVisible, `checkout control not visible at ${width}px/${lang}`).toBeTruthy();
        await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
        const total = await page.locator('#mobileTotal').boundingBox();
        expect(total.y + total.height).toBeLessThanOrEqual(summary.y + summary.height + 1);
      }
      await page.screenshot({ path: path.join(evidence, `${testInfo.project.name}-${width}-${lang}.png`), fullPage: true });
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
  await page.locator('#lines .remove').click();
  await expect(page.locator('#lines .cart-line')).toHaveCount(0);
  await page.locator('#kind').selectOption('TAKEAWAY');
  await expect(page.locator('#kind')).toHaveValue('TAKEAWAY');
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
    await expect(page.locator('#lastPrintKind option')).toHaveCount(2);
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
