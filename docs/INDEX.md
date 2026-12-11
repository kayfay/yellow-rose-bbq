# Yellow Rose BBQ — Documentation Index

## Public Architecture & Engineering Docs
- [README.md](../README.md): Project overview, local staging server, and verification commands.
- [AGENTS.md](../AGENTS.md): Agent operational invariants, verification gates, and security guardrails.
- [CODING_STANDARDS.md](../CODING_STANDARDS.md): Code review rules, mobile-first touch safety, and plain-English copy policy.
- [DATA_LOCATIONS.md](../DATA_LOCATIONS.md): Canonical locations of SQLite databases, generated analytics JSONs, and encrypted backups.
- [CHANGELOG.md](../CHANGELOG.md): Release history through `v2.4.8`.

## Private Operational & Vendor Docs (Blocked in HTTP/Staging)
- [Yellow_Rose_BBQ_MOXE_Data_Collection_Workflow.docx.md](Yellow_Rose_BBQ_MOXE_Data_Collection_Workflow.docx.md): US Foods MOXE export workflow (do not publish raw wholesale invoices).
- `data/vendor_invoices/` & `data/reports/` (gitignored, mode `0600`): Plaintext vendor invoices, 4-bucket COGS spreadsheets, and `plate_cost_explorer.json`.
- `backups/*.enc` (mode `0600`, dir `0700`): AES-256 encrypted archives managed by `scripts/secure_data_vault.py`.
