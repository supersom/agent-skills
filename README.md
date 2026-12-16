# name-session

A Claude Code plugin that titles the current session, so `/resume` shows a meaningful name.

## Install

```
/plugin marketplace add <path or git URL of this folder>
/plugin install name-session@name-session
```

## Use

```
/name-session:name-session              # Claude picks a title from the conversation
/name-session:name-session my-title     # use your own
```

Run it before `/clear`: it titles the session you are in. Running it again replaces the title, including one set with `/rename`.

## Changes made on your machine

- Appends `custom-title` and `agent-name` entries to the current session's transcript under your Claude config folder.
- Copies the whole transcript to `session-title-backups/` in that folder first. The copies hold everything said in the session and are not removed automatically.

## Limits

- The transcript entry format is undocumented. A Claude Code update can break it; `/rename <title>` is the fallback.
- Needs `python3`.
- Tried on Linux with Claude Code 2.1.350. macOS and Windows are untested.

## Uninstall

```
/plugin uninstall name-session@name-session
/plugin marketplace remove name-session
```

Delete `session-title-backups/` if you no longer want the copies.

## Tests

```
python3 -m unittest discover tests
```
