const { test, expect } = require('@playwright/test');

test.describe('Forecasting layout & Shop Reports subtab', () => {
  test('Date picker, projections, then subtab buttons; brief hidden until Reports is picked', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');

    const top = async (sel) => (await page.locator(sel).boundingBox()).y;
    const subtabY = await top('#btn-subtab-predictive');
    const dateY = await top('#forecast-start-date');
    const kpiY = await top('#kpi-card-revenue-container');
    expect(subtabY).toBeLessThan(dateY);
    expect(dateY).toBeLessThan(kpiY);

    await expect(page.locator('#subtab-view-predictive')).toBeVisible();
    await expect(page.locator('#daily-executive-brief-banner')).toBeHidden();
    await expect(page.locator('#ten-tips-container')).toBeHidden();
    await expect(page.locator('#pitmaster-analytics-glossary')).toBeHidden();
    await expect(page.locator('details summary', { hasText: 'Supplier Delivery' })).toBeHidden();
  });

  test('Shop Reports subtab holds the brief, tips, glossary and supplier reference', async ({ page }) => {
    await page.goto('/');
    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await page.click('#btn-subtab-reports');

    const reports = page.locator('#subtab-view-reports');
    await expect(reports).toBeVisible();
    await expect(page.locator('#subtab-view-predictive')).toBeHidden();
    await expect(reports.locator('#daily-sales-bridge-container')).toBeVisible();
    await expect(reports.locator('#daily-ten-tips-section')).toBeHidden();
    await expect(reports.locator('#pitmaster-analytics-glossary')).toBeHidden();
    await expect(reports.locator('details summary', { hasText: 'Supplier Delivery' })).toBeVisible();
  });

  test('Main navigation uses bottom bar with two tabs and no top tab/debug bars', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('.mobile-bottom-nav-btn[data-tab]')).toHaveCount(2);
    await expect(page.locator('.app-tab-navigation')).toHaveCount(0);
    await expect(page.locator('#design-debug-drawer')).toHaveCount(0);
  });
});
