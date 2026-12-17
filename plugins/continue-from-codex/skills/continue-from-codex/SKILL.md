---
name: continue-from-codex
description: Recovers context from prior Codex CLI sessions on the current project by extracting the conversational spine from Codex session transcripts (~/.codex/sessions). Use when the user says "continuing from where codex left off", "pick up from codex", "resume my codex session", "read the codex logs", "codex ran out of credits", or otherwise refers to work done in Codex that isn't in this conversation's context. If a companion skill for the current agent's own history is installed, use that one instead when the prior work happened in this agent.
---

# Continue from Codex

Codex CLI writes every session to `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<uuid>.jsonl`,
pooled together across all projects with no per-project directory. This skill mines
those transcripts for the current project so work started in Codex can continue here
with real continuity instead of guessing.

## Use the script, never read the files

`scripts/transcript.py` is the whole point of this skill. A single session file can
run into the megabytes — mostly tool-call arguments, tool outputs, and injected
AGENTS.md/permissions boilerplate that Codex re-sends every turn. Reading one with
`Read`, `cat`, or `grep` burns enormous context for almost no signal.

```bash
S="${CLAUDE_SKILL_DIR}/scripts/transcript.py"

python3 "$S" --project "$(pwd)" sessions        # what Codex sessions touched this project
python3 "$S" --project "$(pwd)" show latest      # readable transcript of the last one
python3 "$S" --project "$(pwd)" show 2           # by index from `sessions`
python3 "$S" --project "$(pwd)" show 0123abcd    # by session-id prefix
python3 "$S" --project "$(pwd)" search 'push'    # regex across this project's Codex sessions
```

If the path above still holds a placeholder, use the folder that contains this file.
The script uses only the Python 3 standard library and only reads: it never writes
to the Codex folder.

It defaults `--project` to the current directory, so if you're already in the repo
you can drop that flag. Pass it explicitly when checking a different project or a
worktree subdirectory (see Path Matching below). Set `CODEX_HOME` if Codex keeps its
files somewhere other than `~/.codex`.

## Path matching is exact, not prefix

Codex records the literal `cwd` a session started in, and sessions are matched by
exact absolute-path equality — there is no encoding scheme to reverse. Two consequences:

- A session run from a git worktree has a *different* cwd than the parent repo and
  will not show up under the parent's listing. If the user's prior Codex work
  happened inside a worktree, pass `--project` pointing at that worktree path directly.
- `sessions` with no matches doesn't necessarily mean Codex was never used here —
  check whether the work happened in a worktree or a differently-cased/symlinked
  path before concluding there's nothing to recall.

## How to recall

**Start narrow and widen only if you must.**

1. `sessions` — lists matches for this exact project path, newest first, with each
   session's opening prompt. Cheap, and usually tells you which one matters.
2. `show latest` — the most recent session. For "pick up where codex left off,"
   this is normally the whole job.
3. Only if that doesn't answer it: `search '<keyword>'` to find which session
   discussed a topic, then `show <that-session>` for detail. Walk back further only
   if the user's follow-up shows the briefing missed something.

Subagent sessions (Codex's own internal checks, e.g. a "guardian" safety pass) are
excluded by default since they're not conversation the user had — pass
`--include-subagents` only if the main session explicitly references one and you
need to see what it did.

## Cross-referencing other local state

A session picking up after another agent usually needs the project's own state too:
a `DEVLOG.md` or notes in the repo, `AGENTS.md`, and any memory the user keeps for
the project. Check whichever of those exist.

**Always verify against the actual repo state before reporting what happened.**
Transcripts record what was *said*, not necessarily what landed. Check `git log`,
`git status --short --branch`, and `git diff` in the relevant worktree — a session
can be truncated (ran out of usage, was interrupted) right after the user approved
an action like "commit, push and deploy" but before it executed. That gap is exactly
the kind of thing worth surfacing, not silently assuming completed.

## The briefing

Publish a compact briefing before making changes, unless the user asked only a
direct question:

```markdown
## Recall: <project name> (from Codex)
Last Codex session (<date>) — opened with "<first prompt>"

**What happened**
- <the substance, not a play-by-play>

**Left off**
- <verified current state — cross-check git/files, don't just repeat the transcript>

**Open threads**
- <anything unfinished, backlogged, or explicitly deferred>
```

## Reading Codex's event shape

Codex rollout files interleave `message` (role user/assistant/developer — developer
is boilerplate, already filtered out), `function_call`/`function_call_output` (tool
use — the script shows the call, not the often-huge output), and `reasoning`
(thinking summaries, off by default — pass `--include-reasoning` if the *why* behind
a decision matters, not just the *what*). Sessions may also contain `compacted`
markers where Codex's own context compaction kicked in; the script reads the flat
event stream regardless, so this doesn't need special handling.

## Safety

Codex transcripts may contain secrets, private notes, or unrelated user data typed
during shell commands. Use them only to situate the current task. Do not quote
sensitive values into final answers, commits, or generated files.
