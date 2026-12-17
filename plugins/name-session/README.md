# name-session

Names the current coding agent session: a short moniker, and a title for the agent's session list.

| Agent | Title | Moniker |
|---|---|---|
| Claude Code | set | saved beside the transcript |
| Codex | set | saved beside the session file; Codex does not display it |
| Others | left unchanged; rename by hand if you stated one | suggested only |

The title is written only when the agent can base it on the conversation or you state one, so automatic titling is otherwise left alone.

## Install

Claude Code:

```
/plugin marketplace add supersom/agent-skills
/plugin install name-session@supersom-skills
```

Codex:

```
codex plugin marketplace add supersom/agent-skills
codex plugin add name-session@supersom-skills
```

Then type `$name-session`. Or copy `skills/name-session/` into `~/.codex/skills/`.

## Use

```
/name-session:name-session                          # Claude writes both names
/name-session:name-session my-moniker               # your moniker
/name-session:name-session "A title of your own"    # your title
```

Each run sets a **title**, shown by `/resume`, and a kebab-case **moniker** for status lines. Run it before `/clear`: it names the session you are in. Running it again replaces both, including a title set with `/rename`.

The plugin does not change your status line. To show the moniker, have your script read the file beside the transcript:

```bash
transcript=$(echo "$input" | jq -r '.transcript_path // empty')
moniker=$(cat "${transcript%.jsonl}.moniker" 2>/dev/null)
```

## Changes made on your machine

Claude Code:

- When a title is set, appends `custom-title` and `agent-name` entries to the session's transcript, after copying the whole transcript to `session-title-backups/` in your config folder. The copies hold everything said in the session and are not removed automatically.
- Writes the moniker to `<session-id>.moniker` beside the transcript.

Codex:

- When a title is set, starts `codex app-server` briefly and calls `thread/name/set`.
- Writes the moniker to a `.moniker` file beside the session's rollout file.

## Limits

- Claude Code's transcript entry format is undocumented, and Codex's app server is marked experimental. An update to either can break this.
- In Claude Code, the name shown on the input box's top border (the session's agent name) is state held by the running app. The script writes the new name into the transcript, but a live session can write its old name back, so the border may keep showing it until you restart or resume. The title in `/resume` and the moniker in the status line do change. To change the border label of a live session, type `/rename <name>` yourself. This was seen once, and the cause is inferred from the transcript, not confirmed.
- Needs `python3`. The status line snippet above also needs `jq`.
- Tried on Linux with Claude Code 2.1.350 and 2.1.351, and with `codex exec` on Codex 0.167.2, where the title and moniker were saved. Installing the plugin in Codex was checked from a local folder and from this repo; running it after a marketplace install has not been tried. An interactive Codex session, its approval prompt for writing to `~/.codex` and the title's appearance in the resume list have not been tried. macOS and Windows are untested.

## Uninstall

```
/plugin uninstall name-session@supersom-skills
/plugin marketplace remove supersom-skills
```

For Codex, delete `~/.codex/skills/name-session/`. Delete `session-title-backups/` if you no longer want the copies.

## Tests

```
python3 -m unittest discover tests
```
