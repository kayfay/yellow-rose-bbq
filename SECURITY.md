# Security Policy — Yellow Rose BBQ

## Public Repository Boundary
`yellow-rose-bbq` is a **public** repository serving GitHub Pages (`sausage.allen.tools`).

**NEVER commit, log, or embed in public JSON/JS/HTML bundles:**
- `.env` secrets (`CLOVER_API_KEY`, `CLOVER_MERCHANT_ID`, `TELEGRAM_BOT_TOKEN`, `DATA_VAULT_KEY`, `PLATE_VAULT_PASSPHRASE`)
- Raw US Foods vendor invoices, customer account IDs, or wholesale unit prices
- Staff operational schedules (`STAFF_ROSTER.md`) or plaintext `plate_cost_explorer.json`
- SQLite POS databases (`*.db`, `*.sqlite*`) or `.orig` backup copies of COGS spreadsheets

## File Permission Standards
- `0600`: `.env`, `*.db`, `data/vendor_invoices/*`, `backups/*.enc`, `STAFF_ROSTER.md`
- `0700`: `backups/`, `data/vendor_invoices/reports/`
- `0644`: static source/config files (`index.html`, `*.js`, `*.css`, `CNAME`)
- `0755`: directories and executable scripts (`run_tests.sh`, `scripts/*.sh`)

## Verification Gates
- `scripts/verify_payload_hygiene.py` enforces zero secret/wholesale leaks and `payloads.js <= 750 KB`.
- `clover_api/tests/test_public_bundle_zero_leak.py` validates zero public leaks and HTTP `403` blocking (including `%2e` URL-encoded bypasses) in `scripts/shared_http_security.py`.
- All read-only analytics consumers open SQLite with `?mode=ro` (`uri=True`) and parameterized SQL (`?`).
