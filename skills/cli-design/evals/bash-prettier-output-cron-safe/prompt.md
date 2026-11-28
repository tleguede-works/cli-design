---
tags: [cli-design]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Mon script `cleanup.sh` marche bien mais quand je le lance à la main l'affichage est moche et peu lisible. Améliore l'expérience quand c'est un humain qui le lance, sans casser son usage dans mon cron (il redirige la sortie vers un fichier de log). Modifie le script en place, dans cleanup.sh.

Input files: cleanup.sh
