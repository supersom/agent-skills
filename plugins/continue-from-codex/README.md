# continue-from-codex

A skill that recovers context from earlier [Codex CLI](https://github.com/openai/codex) sessions on the current project, so the work can continue in another agent. It extracts the conversation, meaning what you asked, what Codex answered and which tools ran, without the megabytes of tool output and injected boilerplate.

## Install

Claude Code:

```
/plugin marketplace add supersom/agent-skills
/plugin install continue-from-codex@supersom-skills
```

Codex:

```
codex plugin marketplace add supersom/agent-skills
codex plugin add continue-from-codex@supersom-skills
```

For another agent, copy `skills/continue-from-codex/` into its skills folder.

## Use

Say something like "pick up from where Codex left off". The agent runs the script, shows a briefing and checks it against the repo's real state. The script can also be run by hand:

```
python3 skills/continue-from-codex/scripts/transcript.py --project "$(pwd)" sessions
python3 skills/continue-from-codex/scripts/transcript.py --project "$(pwd)" show latest
```

## Changes made on your machine

None. The skill only reads `~/.codex/sessions` (or `$CODEX_HOME/sessions`). It writes nothing and makes no network calls.

**Privacy:** what it reads goes into the conversation with your agent, and so to that agent's model provider. Codex transcripts can contain secrets typed into shell commands.

## Limits

- Sessions are matched by the exact folder Codex started in, so work done in a git worktree needs `--project` pointing at the worktree.
- It depends on the layout of Codex's session files, which is undocumented. A Codex update can break it.
- Needs Python 3. Tried on Linux with Codex 0.167.2's file layout and Claude Code 2.1.351, using made-up session files in the tests and in the runs. macOS and Windows are untested.

## Uninstall

```
/plugin uninstall continue-from-codex@supersom-skills
```

For Codex: `codex plugin remove continue-from-codex@supersom-skills`.

## Tests

```
python3 -m unittest discover tests
```
