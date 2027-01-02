const { chromium } = require('@playwright/test');

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  });

  try {
    const page = await browser.newPage();

    await page.addInitScript(() => {
      window.print = () => {
        window.__printCalled = true;
        window.__printClass = document.body.className;

        setTimeout(() => {
          window.dispatchEvent(new Event('afterprint'));
        }, 100);
      };
    });

    await page.goto('http://127.0.0.1:4177/POS.html');

    const id = 'G8.20-SYNTHETIC-KITCHEN-TEST-001';

    await page.locator('#history [role="button"]')
      .filter({ hasText: id }).click();

    await page.locator('#kitchenPreview').click();

    await page.waitForFunction(
      () => window.__printCalled === true
    );

    await page.waitForFunction(
      () => !document.body.classList.contains('kitchen-test-print')
    );

    const result = await page.evaluate(() => ({
      printCalled: window.__printCalled,
      classAtPrint: window.__printClass,
      finalBodyClass: document.body.className,
      layout: getComputedStyle(
        document.querySelector('main > .layout')
      ).display,
      header: getComputedStyle(
        document.querySelector('body > header')
      ).display
    }));

    console.log('Real application print-path test:', result);

    console.log(
      'PASS:',
      result.printCalled === true &&
      result.classAtPrint.includes('kitchen-test-print') &&
      result.finalBodyClass === '' &&
      result.layout === 'grid' &&
      result.header === 'flex'
    );
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
