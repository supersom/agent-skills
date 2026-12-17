# Placeholders in SKILL.md

Claude Code substitutes these in SKILL.md before the model reads it. It does not substitute them in files the skill reads later, such as this one.

- Paths into the skill's own folder: write them as `${CLAUDE_SKILL_DIR}/...`.
- `$ARGUMENTS`: a sentence such as "if `$ARGUMENTS` is empty" turns into nonsense. Put it once inside tags, `<request>$ARGUMENTS</request>`, and refer to the tags.
- Never name a placeholder in prose in SKILL.md, or it gets replaced there too.
