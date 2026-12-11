const { test, expect } = require('@playwright/test');
const pkg = require('../../package.json');

test.describe('v2.0.0 & v2.1.0 Facelift: Mobile-First Ergonomics, Touch-Safe Charts, Executive BI & Debug Harness', () => {

  test('Mobile Viewport (< 768px): Sticky bottom nav switches tabs & charts enforce non-interactive touch-safe invariant with pre-baked face labels', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/');

    // 1. Verify version badge matches package.json and sticky mobile bottom navigation bar
    await expect(page.locator('.version-badge')).toContainText(`v${pkg.version}`);
    const bottomNav = page.locator('.mobile-bottom-nav');
    await expect(bottomNav).toBeVisible();

    const navPrepBtn = page.locator('.mobile-bottom-nav-btn[data-tab="sausage-tracker"]');
    const navForecastBtn = page.locator('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');

    // Verify ergonomic touch target height (>= 44px)
    const navBox = await navForecastBtn.boundingBox();
    expect(navBox.height).toBeGreaterThanOrEqual(44);

    // Switch to Analytics via mobile bottom navigation bar
    await navForecastBtn.click();
    await expect(navForecastBtn).toHaveClass(/active/);
    await expect(page.locator('#tab-forecasting-analytics')).toHaveClass(/active/);

    // Wait for charts to render
    await expect(page.locator('#kpi-brisket-lbs')).not.toHaveText('--', { timeout: 10000 });
    await expect(page.locator('#plotly-predictive-velocity-chart')).toBeVisible();

    // Verify mobile >=16px legibility on Daily Brief text and pre-baked face callouts
    const briefFontSize = await page.locator('#daily-brief-insight').evaluate(el => parseFloat(window.getComputedStyle(el).fontSize));
    expect(briefFontSize).toBeGreaterThanOrEqual(16);

    const faceBadges = page.locator('#subtab-view-predictive .mobile-chart-face-badges');
    await expect(faceBadges).toBeVisible();
    await expect(faceBadges).toContainText('PEAK:');

    // Switch subtab to render ARIMA / D3 meat sales chart too
    await page.click('#btn-subtab-arima');
    await expect(page.locator('#plotly-meat-sales-chart svg').first()).toBeVisible({ timeout: 15000 });
    await expect(page.locator('#subtab-view-arima .mobile-chart-face-badges')).toBeVisible();

    // Render the shift heatmap too (only drawn once its subtab is opened)
    await page.click('#btn-subtab-shift');
    await expect(page.locator('#plotly-shift-heatmap')).toHaveAttribute('data-mobile-static', 'true', { timeout: 15000 });

    // Verify strict mobile non-interactive chart invariant (< 768px)
    const chartSelectors = [
      '#plotly-predictive-velocity-chart',
      '#plotly-shift-heatmap',
      '#plotly-meat-sales-chart'
    ];

    for (const selector of chartSelectors) {
      const attr = await page.locator(selector).getAttribute('data-mobile-static');
      expect(attr).toBe('true');

      const styles = await page.locator(selector).evaluate((el) => {
        const computed = window.getComputedStyle(el);
        return {
          pointerEvents: computed.pointerEvents,
          touchAction: computed.touchAction
        };
      });
      expect(styles.pointerEvents).toBe('none');
      expect(styles.touchAction).toBe('pan-y');
    }

    // Switch back to Prep tab via mobile bottom nav
    await navPrepBtn.click();
    await expect(navPrepBtn).toHaveClass(/active/);
    await expect(page.locator('#tab-sausage-tracker')).toHaveClass(/active/);
  });

  test('Removed Design Token & Viewport Debug Drawer is absent from DOM', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('#btn-toggle-debug-drawer')).toHaveCount(0);
    await expect(page.locator('#design-debug-drawer')).toHaveCount(0);
  });

  test('Executive BI & Plain-English Daily Brief: Renders Insight, Action, Sales Breakdown, Bullet Bars & 7-Day Sparklines', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    await page.click('.mobile-bottom-nav-btn[data-tab="forecasting-analytics"]');
    await page.click('#btn-subtab-reports');

    await expect(page.locator('#daily-executive-brief-banner')).toBeVisible();
    await expect(page.locator('#btn-print-daily-brief')).toBeVisible();

    const insightText = await page.locator('#daily-brief-insight').textContent();
    const actionText = await page.locator('#daily-brief-action').textContent();
    expect(insightText).toContain('$');
    expect(insightText.toLowerCase()).toContain('typical');
    expect(actionText.toLowerCase()).toContain('brisket');

    // Verify Plain-English Sales & Meat Cost Breakdown strip
    const expSales = await page.locator('#bridge-expected-val').textContent();
    const leftover = await page.locator('#bridge-leftover-val').textContent();
    expect(expSales).toContain('$');
    expect(leftover).toContain('$');

    // Verify Stephen Few Bullet Bars and Tufte 7-Day Sparklines inside KPI cards
    await expect(page.locator('#kpi-card-revenue-container .kpi-bullet-track')).toBeVisible();
    await expect(page.locator('#kpi-card-revenue-container .kpi-sparkline-svg')).toBeVisible();
    await expect(page.locator('#kpi-card-brisket-container .kpi-bullet-track')).toBeVisible();
    await expect(page.locator('#kpi-card-brisket-container .kpi-sparkline-svg')).toBeVisible();
  });

  test('Sausage Recipe Math Parity: Link estimates and Day 2 checklist verification match across recipes', async ({ page }) => {
    await page.goto('/');

    for (const recipeKey of ['jalapeno-cheddar', 'classic-beef', 'mild-sausage']) {
      await page.click(`.recipe-pill[data-recipe="${recipeKey}"]`);
      const expectedLinks = await page.locator('#est-links-expected').textContent();
      const verifLinks = await page.locator('#verif-yield-links').textContent();
      expect(verifLinks.startsWith(expectedLinks.trim())).toBe(true);
      expect(Number(expectedLinks)).toBeGreaterThan(0);
    }

    // Verify Classic Beef displays custom Step 9 and Step 11 (no jalapeño/cheese mention) and curing salt weight > 0
    await page.click('.recipe-pill[data-recipe="classic-beef"]');
    const curingText = await page.locator('#verif-cure').textContent();
    expect(curingText).toContain('60 g');
    const step9Text = await page.locator('.task-row[data-step="9"] .task-content p').textContent();
    expect(step9Text.toLowerCase()).not.toContain('jalapeño');
    const step11Text = await page.locator('.task-row[data-step="11"] .task-content p').textContent();
    expect(step11Text).toContain('Fold in powdered milk and ice water until sticky.');
  });

});
