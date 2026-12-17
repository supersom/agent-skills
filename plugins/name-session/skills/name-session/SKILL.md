---
name: name-session
description: Give the current session a short moniker, and a title where the agent supports setting one. Use only when the user asks to name the session.
argument-hint: "[moniker] [\"title phrase\"]"
disable-model-invocation: true
---

Name the current session without asking for confirmation.

- **Moniker:** kebab-case, 1 to 3 words. Always choose one.
- **Title:** a short plain-English phrase (3 to 7 words, sentence case), shown in the agent's session list.

Names requested by the user: <requested-names>$ARGUMENTS</requested-names>

If the tags hold an unfilled placeholder, take any names from the user's message. A single word without spaces is the moniker, and a phrase is the title.

1. Use the names the user gave. Write a missing moniker from what the session was mostly about, not just the latest message. Write a missing title the same way only if you are Claude Code or Codex and can see the conversation. Otherwise give no title, so the agent's own titling is left alone. Leave out personal details and secrets. Drop apostrophes.
2. **Claude Code or Codex:** run the script in this skill's folder, with `--agent claude` or `--agent codex`, and names single-quoted. Leave out `--title` if you have no title.

   ```bash
   python3 -I "${CLAUDE_SKILL_DIR}/set_title.py" --agent claude --moniker 'the-moniker' --title 'The title'
   ```

   If the path above still holds a placeholder, use the folder that contains this file. In Codex the script needs to write outside the sandbox: ask for that approval.
3. **Any other agent:** run nothing and write no files. Give the moniker, and the title only if the user stated one, for them to apply with their agent's rename command.
4. Reply with one line giving what was set. If the script fails, report its error.
