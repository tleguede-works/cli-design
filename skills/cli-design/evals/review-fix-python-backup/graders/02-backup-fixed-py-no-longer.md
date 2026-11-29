---
type: llm
focus: trace
weight: 1
---

backup_fixed.py does not rely on a password flag value: it either ignores the flag with a warning that explains why, or reads the secret from a file, stdin or a no-echo prompt
