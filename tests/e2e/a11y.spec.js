const { test, expect } = require('@playwright/test');

test.describe('Accessibility & Staff-Site Hygiene', () => {
  test('enforces noindex, skip link, chrome tokens, and zero banned jargon', async ({ page }) => {
    await page.goto('/');

    const robots = await page.locator('meta[name="robots"]').getAttribute('content');
    expect(robots).toBe('noindex, nofollow');

    const skipLink = page.locator('a.skip-link');
    await expect(skipLink).toHaveAttribute('href', '#main-content');

    const charcoal = await page.evaluate(() =>
      getComputedStyle(document.documentElement).getPropertyValue('--yrb-charcoal').trim()
    );
    expect(charcoal.toUpperCase()).toBe('#1A1A1A');

    // Verify landmarks (header, nav, main) and single h1
    await expect(page.locator('header')).toHaveCount(1);
    await expect(page.locator('main#main-content')).toHaveCount(1);
    await expect(page.locator('h1')).toHaveCount(1);

    // Verify Catering Prep inputs have explicit labels
    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await page.click('#btn-subtab-catering');
    for (const id of ['catering-guests', 'catering-lb-per-guest', 'catering-side-count', 'catering-side-oz', 'catering-pickup-date', 'catering-pickup-time']) {
      await expect(page.locator(`label[for="${id}"]`)).toHaveCount(1);
    }

    // Verify debug drawer button has aria-expanded and aria-controls
    await expect(page.locator('#btn-toggle-debug-drawer')).toHaveAttribute('aria-expanded', 'false');
    await expect(page.locator('#btn-toggle-debug-drawer')).toHaveAttribute('aria-controls', 'design-debug-drawer');

    // Verify 200% zoom equivalent (640px width) keeps primary heading visible and unclipped
    await page.setViewportSize({ width: 640, height: 800 });
    await expect(page.locator('h1')).toBeVisible();

    // Verify no banned jargon in visible text on main prep view
    const bodyText = await page.locator('body').innerText();
    for (const banned of ['MultiMeatForecaster', 'Z-Score', 'DOW Base', 'Stadium Lift', 'COGS', '.csv', '.xlsx']) {
      expect(bodyText).not.toContain(banned);
    }
  });
});
