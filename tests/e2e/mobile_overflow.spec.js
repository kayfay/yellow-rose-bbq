const { test, expect } = require('@playwright/test');

for (const vp of [
  { name: '390x844', width: 390, height: 844 },
  { name: '360x740', width: 360, height: 740 },
  { name: '768x1024', width: 768, height: 1024 }
]) {
  test(`zero horizontal overflow at ${vp.name} on Sausage, Forecasting, and Catering Prep`, async ({ page }) => {
    await page.setViewportSize({ width: vp.width, height: vp.height });
    await page.goto('/');

    const checkNoOverflow = async (label) => {
      const dims = await page.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth
      }));
      expect(dims.scrollWidth, `${label} overflowed at ${vp.name}`).toBeLessThanOrEqual(dims.innerWidth);
    };

    await checkNoOverflow('Sausage Prep');
    await page.click('#tab-btn-forecasting');
    await checkNoOverflow('Forecasting');
    await page.click('#btn-subtab-catering');
    await checkNoOverflow('Catering Prep');
  });
}
