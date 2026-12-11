# Yellow Rose BBQ — Local Operations & Cron Runbook

## 1. Installing Local Crontab
Run `bash scripts/setup_hourly_cron.sh` to print the Tuesday–Sunday crontab entries (Mondays dark/closed):
- Every 30 min (10:00–23:00 Tue–Sun): `scripts/cron_smokehouse_pipeline.sh --auto >> logs/cron.log 2>&1`
- Morning brief (6:30 AM Tue–Sun): `scripts/cron_smokehouse_pipeline.sh --brief >> logs/cron.log 2>&1`
- Inbound Telegram poll (every 10 min 11:00–20:00 Tue–Sun): `.venv/bin/python3 scripts/telegram_dispatcher.py --inbound >> logs/cron.log 2>&1`

## 2. Concurrency & Safety Guards
- `scripts/cron_smokehouse_pipeline.sh` acquires a non-blocking `flock` lock so overlapping cron ticks exit cleanly.
- All analytics stages are fault-isolated; a single stage failure logs `[WARN]` without aborting `build_payloads.py`.
- `git push` failures exit non-zero (never silently swallowed).

## 3. Troubleshooting
- Check `logs/cron.log` for stage warnings or Clover API timeouts.
- Run `.venv/bin/python .agents/hooks/pre_commit_security_check.py` to verify `payloads.js <= 750 KB` and zero leaked secrets.
- Run `bash scripts/test_staging_suite.sh` to execute all JS, Python, worker, and Playwright verification gates.

## 4. Dependency Security Audits
- Node.js: `npm run audit` (`npm audit --omit=dev --audit-level=high`)
- Python (optional local CVE scan): `.venv/bin/pip-audit -r requirements.txt`
