const { test, expect } = require('@playwright/test');

test.describe('Security Headers & Sensitive Path Blocking', () => {
  test('blocks /.env, encoded bypasses, plaintext vault, and DB paths with HTTP 403', async ({ request }) => {
    const forbiddenPaths = [
      '/.env',
      '/%2eenv',
      '/clover_api/analytics/plate_cost_explorer.json',
      '/clover_api/data/clover_sales.db',
      '/STAFF_ROSTER.md',
    ];

    for (const p of forbiddenPaths) {
      const resp = await request.get(p);
      expect(resp.status(), `Expected 403 for GET ${p}`).toBe(403);
    }
  });
});
