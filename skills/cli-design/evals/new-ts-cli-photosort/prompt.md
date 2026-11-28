---
tags: [cli-design]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Je veux un petit CLI en TypeScript, `photosort`, qui range un dossier de photos dans des sous-dossiers année/mois d'après la date de modification des fichiers. Il me faut un --dry-run, et une sortie JSON pour que mon script de sauvegarde puisse la lire. Crée le projet dans ./photosort (pas besoin de lancer npm install).
