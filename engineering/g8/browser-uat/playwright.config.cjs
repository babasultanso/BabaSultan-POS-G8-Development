'use strict';
const { defineConfig } = require('@playwright/test');
const fs = require('node:fs');

const candidates = process.env.G8_UAT_BROWSERS
  ? process.env.G8_UAT_BROWSERS.split(',').map(x => x.trim()).filter(Boolean)
  : process.platform === 'win32'
    ? [
        ...(fs.existsSync('C:/Program Files/Google/Chrome/Application/chrome.exe') ? ['chrome'] : []),
        ...(fs.existsSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe') ? ['msedge'] : [])
      ]
    : ['chromium'];

module.exports = defineConfig({
  testDir: './tests',
  timeout: 45000,
  expect: { timeout: 7000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['json', { outputFile: '../../../reports/evidence/g8-phase-4-automated/playwright-results.json' }]],
  outputDir: './test-results',
  use: { baseURL: 'http://127.0.0.1:4177', headless: true, viewport: { width: 1280, height: 900 }, trace: 'retain-on-failure' },
  projects: candidates.map(channel => ({ name: channel, use: { channel } })),
  webServer: {
    command: 'node fixture_server.cjs',
    cwd: __dirname,
    url: 'http://127.0.0.1:4177',
    reuseExistingServer: false,
    timeout: 10000
  }
});
