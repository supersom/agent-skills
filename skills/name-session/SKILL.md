---
name: name-session
description: Give the current session a title for /resume and a short moniker.
argument-hint: "[moniker] [\"title phrase\"]"
disable-model-invocation: true
---

Name the current session without asking for confirmation. It gets two names:

- **Title**, shown in `/resume`: a short plain-English phrase (3 to 7 words, sentence case).
- **Moniker**, for a status line: kebab-case, 1 to 3 words.

Names requested by the user: <requested-names>$ARGUMENTS</requested-names>

1. In the tags above, a single word without spaces is the moniker, and a phrase is the title. Both may be given. Write whichever is missing, describing what this session was mostly about, not just the latest message. Leave out personal details and secrets. Drop apostrophes.
2. Run, with both single-quoted:

   ```bash
   python3 -I "${CLAUDE_SKILL_DIR}/set_title.py" 'The title' 'the-moniker'
   ```

3. Reply with one line giving both. If the script fails, report its error and suggest `/rename The title`.
