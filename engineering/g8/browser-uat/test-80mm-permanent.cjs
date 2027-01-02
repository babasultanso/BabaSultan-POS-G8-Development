const { chromium } = require('@playwright/test');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  });

  try {
    const page = await browser.newPage();
    await page.addInitScript(() => { window.print = () => {
  window.__printSnapshot = {
    bodyClass: document.body.className,
    layout: getComputedStyle(document.querySelector("main > .layout")).display,
    header: getComputedStyle(document.querySelector("body > header")).display
  };
}; });
    await page.goto('http://127.0.0.1:4177/POS.html');

    const id = 'G8.20-SYNTHETIC-KITCHEN-TEST-001';
    await page.locator('#history [role="button"]').filter({ hasText: id }).click();
    await page.locator('#kitchenPreview').click();
    await page.waitForFunction(
  () => window.__printSnapshot !== undefined,
  { timeout: 5000 }
);

console.log(
  "Print snapshot:",
  await page.evaluate(() => window.__printSnapshot)
);

await page.emulateMedia({ media: 'print' });

    const state = await page.evaluate(() => ({
      bodyClass: document.body.className,
      layoutDisplay: getComputedStyle(document.querySelector('main > .layout')).display,
      headerDisplay: getComputedStyle(document.querySelector('body > header')).display,
      sessionDisplay: getComputedStyle(document.querySelector('body > .session-strip')).display,
      mainHeight: getComputedStyle(document.querySelector('body > main')).height,
      ticketDisplay: getComputedStyle(document.querySelector('#ticket')).display
    }));

    const height = await page.locator('#ticket').evaluate(
      el => Math.ceil(el.getBoundingClientRect().height + 4)
    );

    const pdf = await page.pdf({
      width: '80mm',
      height: `${height}px`,
      printBackground: true,
      margin: { top: '0mm', right: '0mm', bottom: '0mm', left: '0mm' }
    });

    fs.writeFileSync('G8-20-KITCHEN-80MM-PERMANENT-TEST.pdf', pdf);

    const source = pdf.toString('latin1');
    console.log('CSS state:', state);
    console.log('PDF bytes:', pdf.length);
    console.log('Actual pages:', (source.match(/\/Type\s*\/Page(?!s)\b/g) || []).length);
    console.log('MediaBox:', [...source.matchAll(/\/MediaBox\s*\[([^\]]+)\]/g)].map(x => x[1]));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
