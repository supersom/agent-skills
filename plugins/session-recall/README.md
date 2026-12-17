# session-recall

A skill that recovers context from earlier [Claude Code](https://claude.com/claude-code) sessions in the current project. It extracts the conversation, meaning what you asked, what Claude answered and which tools ran, without the megabytes of tool output and system reminders in the raw transcripts, so work can resume with real continuity.

## Install

Claude Code:

```
/plugin marketplace add supersom/agent-skills
/plugin install session-recall@supersom-skills
```

Codex:

```
codex plugin marketplace add supersom/agent-skills
codex plugin add session-recall@supersom-skills
```

For another agent, copy `skills/session-recall/` into its skills folder.

## Use

Say something like "situate yourself", "what did we do last session" or "recall how we decided on X". The agent runs the script, shows a briefing and checks it against the repo's real state. The script can also be run by hand:

```
python3 skills/session-recall/scripts/transcript.py sessions
python3 skills/session-recall/scripts/transcript.py show latest
python3 skills/session-recall/scripts/transcript.py search 'retry'
```

The live session is left out by default, since its content is already in context. Sessions you renamed show their own title in the list.

## Changes made on your machine

None. The skill only reads the `projects` folder under your Claude Code config directory (`~/.claude`, or `$CLAUDE_CONFIG_DIR`). It writes nothing and makes no network calls.

**Privacy:** what it reads goes into the conversation with your agent, and so to that agent's model provider. Transcripts can contain secrets typed into shell commands. Its trigger phrases are broad, so it can read your transcripts whenever you refer to past work.

## Limits

- It depends on the layout of Claude Code's transcript files, which is undocumented. An update can break it.
- Needs Python 3. Tried on Linux with Claude Code 2.1.351, using made-up transcripts in the tests and in the runs. Other agents, macOS and Windows are untested.

## Uninstall

```
/plugin uninstall session-recall@supersom-skills
```

For Codex: `codex plugin remove session-recall@supersom-skills`.

## Tests

```
python3 -m unittest discover tests
```
