const { test, expect } = require('@playwright/test');

test.describe('Broken Payload Resilience', () => {
  test('renders shell and Catering Prep without uncaught errors when payloads.js is empty', async ({ page }) => {
    const pageErrors = [];
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.route('**/clover_api/analytics/payloads.js*', (route) =>
      route.fulfill({ status: 200, contentType: 'application/javascript', body: 'window.BBQ_PAYLOADS = {};' })
    );

    await page.goto('/');
    await expect(page.locator('header.app-header')).toBeVisible();
    await expect(page.locator('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]')).toBeVisible();

    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await page.click('#btn-subtab-catering');
    await expect(page.locator('#subtab-view-catering')).toBeVisible();
    expect(pageErrors).toEqual([]);
  });
});
