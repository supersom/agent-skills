---
name: session-recall
description: Recovers context from earlier Claude Code sessions in the current project by extracting the conversational spine from ~/.claude/projects transcripts. Use this whenever the user says "situate yourself", "catch up", "recall what we were discussing", "what did we do last session", "pick up where we left off", "remember how we built X", or otherwise refers to prior conversations, earlier decisions, or work from a session that is not in your current context. Trigger it even when the request is embedded inside a larger instruction (e.g. "situate yourself and then add a diagram of the architecture") — recall first, publish the briefing, then do the work. Also trigger when the user talks about past work with "we", "earlier", "last time", or "that thing we did" as though you should already know about it.
---

# Session recall

Claude Code writes every session to `~/.claude/projects/<mangled-cwd>/<session-id>.jsonl`.
Those files are the only record of what you and the user did together before this
conversation started. This skill mines them so you can resume work with real
continuity instead of guessing.

## Use the script, never read the files

`scripts/transcript.py` is the whole point of this skill. Transcripts run from
100 KB to several MB each, and upwards of 90% of that is tool output, file
attachments, and system reminders — content that was already consumed and is
noise on replay. Reading one with `Read`, `cat`, or `grep` burns enormous context
for almost no signal, and is the single most common way this task goes wrong.

The script extracts only the spine: what the user asked, what you replied, and
which tools ran. In practice that turns an 840 KB transcript into ~20 KB.

```bash
S="${CLAUDE_SKILL_DIR}/scripts/transcript.py"

python3 "$S" sessions              # what sessions exist, newest first
python3 "$S" show latest           # readable transcript of the last session
python3 "$S" show 3                # by index from `sessions`
python3 "$S" show 0123abcd         # by session-id prefix
python3 "$S" search 'retry'        # regex across this project's sessions
```

If the path above still holds a placeholder, use the folder that contains this file.

It defaults to the current working directory's project folder. Pass
`--project /some/path` for a different one. Set `CLAUDE_CONFIG_DIR` if Claude Code
keeps its files somewhere other than `~/.claude`. If the prior work happened in
Codex, use the `continue-from-codex` skill where it is installed.

## The newest file is this conversation

`ls -t` puts the *live* session first — the one being appended to right now,
whose content is already in your context. What the user means by "the last
session" is the one before it. The script excludes the live session by default
(it reads `CLAUDE_CODE_SESSION_ID`), so `show latest` gives the right thing.
Don't try to "correct" this by adding `--include-current`.

Two related traps the script already handles, so you don't need to work around
them: file mtime is a bad ordering key (resuming a session touches the file
without adding conversation, making an old session look new), and the folder
name is the cwd with `/` and `.` replaced by `-`.

## How to recall

**Start narrow and widen only if you must.** Most recall questions are about
yesterday's work, and pulling five sessions when one would do is wasted context.

1. `sessions` — read the titles and dates. This is cheap and usually tells you
   which session matters.
2. `show latest` — the most recent prior session. For "situate yourself" and
   "where did we leave off", this is normally the entire job.
3. Only if that didn't contain the answer, widen:
   - `search '<keyword>'` to find which session discussed the topic, then
     `show <that-session>` for the surrounding detail.
   - Walk back one session at a time, newest first.

Widen when the evidence says to — the user's follow-up shows the briefing missed
something, or a targeted question ("how did we decide on X") plainly isn't in the
latest session. Don't preemptively read the whole history. Stay inside the
current project; other projects are out of scope.

## Targeted recall vs. situating

These are different jobs and the user asks for both.

**Situating** ("situate yourself", "what were we doing") wants the shape of
recent work: the thread, where it stopped, what's unfinished.

**Targeted recall** ("recall how the config loader was written", "why did we pick
that library") wants one specific thing reconstructed accurately. Here `search` earns
its keep — find the exact turns, then read around them. Quote or closely
paraphrase what was actually said rather than reconstructing from the gist,
because the value is fidelity to a decision the user half-remembers.

## The briefing

Publish a compact briefing — roughly 10–15 lines. Cut any section that has
nothing real in it; an empty heading is worse than no heading.

```markdown
## Recall: <project name>
Last session (<date>) — "<session title>"

**What we did**
- <the substance, not a play-by-play>

**Decisions**
- <choices made and the reason, where it was stated>

**Left off**
- <the state at the end>

**Open threads**
- <anything unfinished or explicitly deferred>
```

Then carry on with whatever else was asked in the same breath. "Situate yourself
and then add a diagram of the architecture" means: briefing first, then
add the diagram. The briefing goes first so the user can catch a bad recall
before you act on it.

For targeted recall, drop the template and just answer the question directly,
with a line saying which session it came from.

## Accuracy

A transcript records what was *said*, including plans that were abandoned and
files that were described but never written. When the briefing claims something
landed on disk, a quick `git status` or `ls` confirms it — cheap, and it stops
you reporting intentions as accomplishments.

If the history doesn't cover what was asked, say so plainly and stop. "The last
three sessions don't mention the retry logic" is useful. Inventing a plausible
recollection is the one genuinely harmful failure here, because the user will
trust it precisely where their own memory is weakest.

When you're drawing on something uncertain — a decision that was implied rather
than stated — flag it as such rather than presenting it flatly.

## Safety

Transcripts may contain secrets, private notes, or unrelated data typed during
shell commands, and what the script prints goes into this conversation. Use it
only to situate the current task. Do not quote sensitive values into final
answers, commits, or generated files.
