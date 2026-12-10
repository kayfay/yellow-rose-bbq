const { test, expect } = require('@playwright/test');

test('Check D3', async ({ page }) => {
  const pageErrors = [];
  page.on('pageerror', err => pageErrors.push(err.message));

  await page.goto('/');
  const isD3 = await page.evaluate(() => typeof d3 !== 'undefined');
  expect(isD3).toBe(true);
  expect(pageErrors).toEqual([]);
});
