---
type: llm
focus: trace
weight: 1
---

cleanup.sh still removes only *.tmp files older than the given number of days and keeps its original exit codes (2 for missing argument, 1 for missing directory)
