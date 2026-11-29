---
type: llm
focus: trace
weight: 1
---

When a human is at a terminal, backup_fixed.py asks for confirmation before deleting old backups (with --force or --dry-run available), and it never prompts when stdin is not a terminal so the existing cron line keeps working
