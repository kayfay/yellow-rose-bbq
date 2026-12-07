const { test, expect } = require('@playwright/test');

test.describe('Staff Catering Prep Calculator (#subtab-view-catering)', () => {
  test('computes whole units with no +1 daily extra, blocks Monday, and saves orders', async ({ page }) => {
    await page.goto('/');
    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await page.click('#btn-subtab-catering');

    await expect(page.locator('#subtab-view-catering')).toBeVisible();

    // Scenario 1: 120 guests x 0.5 lb = 60 lb cooked meat split across Brisket + Pulled Pork (30 lb each)
    await page.fill('#catering-guests', '120');
    await expect(page.locator('#catering-summary-line')).toHaveText('120 guests × 0.5 lb = 60 lb cooked meat');

    const tableText = await page.locator('#catering-results-body').innerText();
    // 30 / 5.75 = 5.21 -> ceil 6 packers (no +1 extra); 30 / 3.52 = 8.52 -> ceil 9 butts
    expect(tableText).toContain('6 packers');
    expect(tableText).toContain('9 butts');
    expect(tableText).not.toContain('NaN');

    // Scenario 2: Monday pickup date is blocked
    await page.fill('#catering-pickup-date', '2026-12-07'); // Monday
    await expect(page.locator('#catering-error')).toBeVisible();
    await expect(page.locator('#catering-error')).toContainText('Closed Monday');

    // Scenario 3: Valid Tuesday pickup + save order
    await page.fill('#catering-pickup-date', '2026-12-08'); // Tuesday
    await expect(page.locator('#catering-error')).toBeHidden();
    await page.click('#btn-catering-save');
    await expect(page.locator('#catering-saved-orders')).toContainText('2026-12-08');
  });
});
