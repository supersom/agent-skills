---
name: name-session
description: Title the current session so it shows under that name in /resume.
argument-hint: "[title]"
disable-model-invocation: true
---

Title the current session without asking for confirmation.

Title requested by the user: <requested-title>$ARGUMENTS</requested-title>

1. If the tags above contain a title, use it, dropping any apostrophes. If they are empty, choose a short kebab-case name (2 to 6 words) for what this session was mostly about, not just the latest message. Leave out personal details and secrets.
2. Run, with the title single-quoted:

   ```bash
   python3 -I "${CLAUDE_SKILL_DIR}/set_title.py" 'the-title'
   ```

3. Reply with one line giving the title. If the script fails, report its error and suggest `/rename the-title`.
