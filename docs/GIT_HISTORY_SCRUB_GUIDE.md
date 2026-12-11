# Git History Scrub & Key Rotation Runbook (`IMP-450`)

If historical commits prior to `v2.4.8` ever tracked `archive/*.orig` COGS snapshots or `STAFF_ROSTER.md`, coordinate a maintenance window with the repository owner before rewriting history:

1. **Create a full mirror backup** outside the repo (`git clone --mirror`).
2. **Scrub paths** with `git-filter-repo`:
   ```bash
   git filter-repo --invert-paths \
     --path-glob 'archive/*.orig' \
     --path STAFF_ROSTER.md
   ```
3. **Force-push** only after owner confirmation, then rotate any credentials in `.env`, GitHub Actions Secrets, and Cloudflare Worker Secrets (`CLOVER_API_KEY`, `DATA_VAULT_KEY`, `PLATE_VAULT_PASSPHRASE`, `TELEGRAM_BOT_TOKEN`).
4. **Re-verify** with `.venv/bin/python .agents/hooks/pre_commit_security_check.py`.
