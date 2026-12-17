# name-session

A Claude Code plugin that names the current session: a title for `/resume` and a short moniker for your status line.

## Install

```
/plugin marketplace add <path or git URL of the agent-skills repo>
/plugin install name-session@supersom-skills
```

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

- Appends `custom-title` and `agent-name` entries to the current session's transcript under your Claude config folder.
- Writes the moniker to `<session-id>.moniker` beside that transcript.
- Copies the whole transcript to `session-title-backups/` in that folder first. The copies hold everything said in the session and are not removed automatically.

## Limits

- The transcript entry format is undocumented. A Claude Code update can break it; `/rename <title>` is the fallback.
- Needs `python3`. The status line snippet above also needs `jq`.
- Tried on Linux with Claude Code 2.1.350 and 2.1.351. macOS and Windows are untested.

## Uninstall

```
/plugin uninstall name-session@supersom-skills
/plugin marketplace remove supersom-skills
```

Delete `session-title-backups/` if you no longer want the copies.

## Tests

```
python3 -m unittest discover tests
```
