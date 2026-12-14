const { test, expect } = require('@playwright/test');

test.describe('Real-Time Predictive-to-Historical POS Turnover Suite', () => {

  test('Time-travel simulator is hidden and live mode never fabricates actuals', async ({ page }) => {
    const pageErrors = [];
    const consoleErrors = [];

    page.on('pageerror', err => pageErrors.push(err.message));
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // 1. Navigate to Forecasting Analytics tab
    const forecastTabBtn = page.locator('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await expect(forecastTabBtn).toBeVisible();
    await forecastTabBtn.click();
    await page.waitForTimeout(300);

    // 2. Verify Time-Travel Simulator bar is hidden (removed per owner request)
    const simBar = page.locator('#time-travel-control-card');
    await expect(simBar).toBeHidden();

    // 3. Open Hourly Operations & Economics subtab
    const btnPredictive = page.locator('#btn-subtab-predictive');
    await btnPredictive.click();
    await page.waitForTimeout(400);

    // 4. Verify Hourly Turnover Deck is rendered
    const turnoverDeck = page.locator('#hourly-turnover-deck');
    await expect(turnoverDeck).toBeVisible();

    const turnoverCards = page.locator('#hourly-turnover-deck .turnover-card');
    const initialCardCount = await turnoverCards.count();
    expect(initialCardCount).toBeGreaterThanOrEqual(10); // 11 AM - 9 PM operating hours = 11 cards

    // 5. Verify live mode never fabricates actuals from weekday_baseline when a day has no real POS rows
    const liveNoFakeActuals = await page.evaluate(() => {
      const actuals = {
        timezone: 'America/New_York',
        days: {},
        weekday_baseline: { '6': { n: 5, sales_sum: Array(24).fill(500), orders_sum: Array(24).fill(10) } }
      };
      const recs = Array.from({ length: 24 }, (_, h) => ({ hour: h, predicted_revenue: 100, predicted_orders: 2 }));
      const m = window.ShopTime.computeBlendedDayMetrics(actuals, recs, new Date('2026-12-13T20:00:00Z'), '2026-12-13');
      return { hasActuals: m.hasActuals, actualSalesSoFar: m.summary.actualSalesSoFar };
    });
    expect(liveNoFakeActuals.actualSalesSoFar).toBe(0);
    expect(pageErrors).toEqual([]);
    expect(consoleErrors).toEqual([]);
  });
});
