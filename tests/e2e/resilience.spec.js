const { test, expect } = require('@playwright/test');
const fs = require('fs');
const path = require('path');

test.describe('Payload Resilience, Offline & Security Hygiene', () => {
  test('exposes safeStorage, validatePayload, offline banner, and ARIA tablist', async ({ page }) => {
    const t0 = Date.now();
    await page.goto('/');
    expect(Date.now() - t0).toBeLessThan(2500);

    // ARIA tablist + arrow key navigation
    const primaryNav = page.locator('nav.mobile-bottom-nav[aria-label="Primary Navigation"]');
    await expect(primaryNav).toHaveCount(1);
    await expect(page.locator('.mobile-bottom-nav-btn[data-tab="sausage-tracker"]')).toHaveAttribute('aria-selected', 'true');

    // validatePayload warns cleanly on malformed payload without throwing
    const validation = await page.evaluate(() => window.YRB_RESILIENCE.validatePayload({}));
    expect(validation.ok).toBe(false);
    expect(validation.warnings.length).toBeGreaterThan(0);

    // safeStorage round-trip
    const stored = await page.evaluate(() => {
      window.YRB_RESILIENCE.safeStorage.setJSON('yrb_test_v1', { ok: true });
      return window.YRB_RESILIENCE.safeStorage.getJSON('yrb_test_v1', null);
    });
    expect(stored).toEqual({ ok: true });

    // isDataStale24h detects >24h old timestamps & isDateInRange flags out-of-range dates
    const staleOld = await page.evaluate(() => window.YRB_RESILIENCE.isDataStale24h('2020-01-01T00:00:00Z'));
    const staleNow = await page.evaluate(() => window.YRB_RESILIENCE.isDataStale24h(new Date().toISOString()));
    const outOfRange = await page.evaluate(() => window.YRB_RESILIENCE.isDateInRange('2020-01-01', '2026-07-21', '2026-12-01'));
    expect(staleOld).toBe(true);
    expect(staleNow).toBe(false);
    expect(outOfRange).toEqual({ ok: false, message: 'No data for this date' });

    // Offline banner reflects navigator.onLine accurately
    const isOnline = await page.evaluate(() => navigator.onLine);
    if (isOnline) {
      await expect(page.locator('#offline-status-banner')).toBeHidden();
    } else {
      await expect(page.locator('#offline-status-banner')).toBeVisible();
      await expect(page.locator('#offline-status-banner')).toContainText('Offline — showing data from');
    }
  });

  test('client JS contains zero clover.com API URLs', async () => {
    const root = path.resolve(__dirname, '..', '..');
    const files = [
      'app.js',
      'modules/shared/core_utils.js',
      'modules/shared/resilience.js',
      'modules/forecaster/catering_calc.js'
    ];
    for (const rel of files) {
      const content = fs.readFileSync(path.join(root, rel), 'utf8');
      expect(content).not.toMatch(/api\.clover\.com/i);
    }
  });
});
