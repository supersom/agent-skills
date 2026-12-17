# agent-skills

Skills for coding agents, one folder each under `plugins/`.

| Skill | What it does | Works with |
|---|---|---|
| [name-session](plugins/name-session/) | Gives the current session a title and a short moniker | Claude Code, Codex |
| [package-skill](plugins/package-skill/) | Packages a skill you built into a distributable plugin | Claude Code (steps for Codex checked, not run in it) |
| [continue-from-codex](plugins/continue-from-codex/) | Recovers context from earlier Codex sessions on the current project | Claude Code, Codex (installs checked) |

## Install in Claude Code

```
/plugin marketplace add supersom/agent-skills
/plugin install <skill>@supersom-skills
```
