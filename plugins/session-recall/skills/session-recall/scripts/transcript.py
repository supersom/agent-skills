#!/usr/bin/env python3
"""Extract the conversational spine from Claude Code session transcripts.

Session transcripts are JSONL where the overwhelming majority of bytes are tool
results, file attachments, and system reminders -- content that was already
consumed and is worthless on replay. This pulls out the part that carries
intent: what the user asked, what Claude said back, and which tools ran.

Subcommands:
  sessions          list sessions for a project, newest first
  show SESSION      readable transcript of one session
  search PATTERN    regex search across a project's sessions
"""

import argparse
import json
import os
import re
import signal
import sys
from datetime import datetime
from pathlib import Path

# Output is routinely piped into `head`; without this the interpreter prints a
# BrokenPipeError traceback that looks like a real failure.
signal.signal(signal.SIGPIPE, signal.SIG_DFL)

# The live session's own transcript is being appended to as we read it, and its
# contents are already in context. Recall almost always means the session before
# this one, so it is excluded unless explicitly requested.
CURRENT_SESSION = os.environ.get("CLAUDE_CODE_SESSION_ID", "")

SKIP_TOOLS = {"TodoWrite"}
NOISE_RE = re.compile(
    r"<system-reminder>.*?</system-reminder>|<local-command-caveat>.*?</local-command-caveat>",
    re.S,
)
COMMAND_RE = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.S)
COMMAND_ARGS_RE = re.compile(r"<command-args>\s*(.*?)\s*</command-args>", re.S)
STDOUT_RE = re.compile(r"<local-command-stdout>.*?</local-command-stdout>", re.S)


# --------------------------------------------------------------------------
# locating transcripts
# --------------------------------------------------------------------------

def project_dir(cwd):
    """Map a working directory to its projects folder under the Claude Code config directory.

    Claude Code mangles the absolute path by replacing '/' and '.' with '-',
    so /home/user/code/proj becomes -home-user-code-proj. When that guess misses
    (worktrees, relocated projects, renamed dirs) fall back to reading the cwd
    recorded inside each transcript, which is authoritative.
    """
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    root = config / "projects"
    target = os.path.abspath(cwd)

    guess = root / re.sub(r"[/.]", "-", target)
    if guess.is_dir() and any(guess.glob("*.jsonl")):
        return guess

    if not root.is_dir():
        return None
    for cand in root.iterdir():
        if not cand.is_dir():
            continue
        for f in cand.glob("*.jsonl"):
            recorded = first_cwd(f)
            if recorded and os.path.abspath(recorded) == target:
                return cand
            break
    return None


def first_cwd(path):
    try:
        with open(path, errors="replace") as fh:
            for line in fh:
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if obj.get("cwd"):
                    return obj["cwd"]
    except OSError:
        pass
    return None


def last_activity(path):
    """Timestamp of the final recorded event.

    File mtime is not a reliable ordering key: resuming or re-reading a session
    touches the file without adding conversation, so a months-old session can
    look newer than yesterday's. The last timestamp *inside* the file is what
    actually says when the conversation ended. Read from the tail to avoid
    parsing megabytes just to sort.
    """
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 131072))
            chunk = fh.read().decode("utf-8", errors="replace")
        for line in reversed(chunk.splitlines()):
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if obj.get("timestamp"):
                return obj["timestamp"]
        # Tail held no parseable timestamp (very small or unusual file).
        stamps = [e["timestamp"] for e in iter_events(path) if e.get("timestamp")]
        return stamps[-1] if stamps else ""
    except OSError:
        return ""


def session_files(pdir, include_current=False):
    files = sorted(pdir.glob("*.jsonl"), key=last_activity, reverse=True)
    if not include_current and CURRENT_SESSION:
        files = [f for f in files if f.stem != CURRENT_SESSION]
    return files


def resolve(pdir, ref, include_current=False):
    """Resolve a session reference: 'latest', an index (1=newest), or an id prefix."""
    files = session_files(pdir, include_current)
    if not files:
        return None
    if ref in ("latest", "last", "prev", "previous"):
        return files[0]
    if ref.isdigit():
        i = int(ref) - 1
        return files[i] if 0 <= i < len(files) else None
    for f in files:
        if f.stem.startswith(ref):
            return f
    # An explicitly named session may be the current one.
    for f in pdir.glob("*.jsonl"):
        if f.stem.startswith(ref):
            return f
    return None


# --------------------------------------------------------------------------
# parsing
# --------------------------------------------------------------------------

def iter_events(path):
    with open(path, errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def local_time(stamp):
    if not stamp:
        return None
    try:
        dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return dt.astimezone()
    except ValueError:
        return None


def fmt_time(stamp, with_date=True):
    dt = local_time(stamp)
    if not dt:
        return "?"
    return dt.strftime("%b %d %H:%M" if with_date else "%H:%M")


def clean(text):
    text = NOISE_RE.sub("", text or "")
    text = STDOUT_RE.sub("", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def user_text(event):
    """Return the user's actual words, or None for tool results and pure noise."""
    content = (event.get("message") or {}).get("content")
    if isinstance(content, list):
        parts = [b.get("text", "") for b in content
                 if isinstance(b, dict) and b.get("type") == "text"]
        content = "\n".join(parts)
    if not isinstance(content, str):
        return None

    cmd = COMMAND_RE.search(content)
    if cmd:
        args = COMMAND_ARGS_RE.search(content)
        arg = (args.group(1).strip() if args else "")
        # Slash commands are worth a one-line marker but their expanded body is
        # boilerplate that would swamp the transcript.
        return f"[slash command: {cmd.group(1)}{' ' + arg if arg else ''}]"

    return clean(content) or None


def tool_summary(name, inp):
    """One short line describing what a tool call did."""
    if not isinstance(inp, dict):
        return ""
    for key in ("file_path", "notebook_path", "path"):
        if inp.get(key):
            return shorten_path(str(inp[key]))
    if inp.get("command"):
        return " ".join(str(inp["command"]).split())
    if inp.get("pattern"):
        loc = inp.get("path") or inp.get("glob") or ""
        return f"/{inp['pattern']}/{' in ' + shorten_path(str(loc)) if loc else ''}"
    for key in ("description", "prompt", "query", "url", "skill"):
        if inp.get(key):
            return " ".join(str(inp[key]).split())
    return ""


def shorten_path(p):
    home = str(Path.home())
    if p.startswith(home):
        p = "~" + p[len(home):]
    cwd = os.getcwd()
    if p.startswith(cwd + "/"):
        p = p[len(cwd) + 1:]
    return p


def turns(path, include_sidechains=False):
    """Yield (role, timestamp, text) for the conversational spine."""
    for event in iter_events(path):
        etype = event.get("type")
        if event.get("isMeta"):
            continue
        if event.get("isSidechain") and not include_sidechains:
            continue
        stamp = event.get("timestamp")

        if etype == "user":
            text = user_text(event)
            if text:
                yield ("user", stamp, text)

        elif etype == "assistant":
            content = (event.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "text":
                    text = clean(block.get("text", ""))
                    if text:
                        yield ("claude", stamp, text)
                elif btype == "tool_use":
                    name = block.get("name", "?")
                    if name in SKIP_TOOLS:
                        continue
                    yield ("tool", stamp, f"{name}\t{tool_summary(name, block.get('input'))}")


def overview(path):
    """Cheap per-session facts for the listing."""
    title = None
    custom_title = None
    branch = None
    first_prompt = None
    prompts = 0
    first_ts = last_ts = None

    for event in iter_events(path):
        if event.get("type") == "ai-title" and event.get("aiTitle"):
            title = event["aiTitle"]  # rewritten as the session evolves; keep the last
        if event.get("type") == "custom-title" and event.get("customTitle"):
            custom_title = event["customTitle"]  # set by /rename; wins over the automatic title
        if event.get("gitBranch"):
            branch = event["gitBranch"]
        stamp = event.get("timestamp")
        if stamp:
            first_ts = first_ts or stamp
            last_ts = stamp
        if (event.get("type") == "user" and not event.get("isMeta")
                and not event.get("isSidechain")):
            text = user_text(event)
            if text and not text.startswith("[slash command:"):
                prompts += 1
                if first_prompt is None:
                    first_prompt = " ".join(text.split())

    return {
        "id": path.stem,
        "title": custom_title or title,
        "branch": branch,
        "prompts": prompts,
        "first_prompt": first_prompt,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "kb": path.stat().st_size // 1024,
        "is_current": path.stem == CURRENT_SESSION,
    }


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def cmd_sessions(args, pdir):
    files = session_files(pdir, args.include_current)[: args.limit]
    if not files:
        print("No prior sessions for this project.")
        print("(Only the current session exists -- there is nothing to recall.)")
        return

    print(f"Project: {pdir.name}")
    print(f"{len(files)} session(s), newest first\n")
    for i, f in enumerate(files, 1):
        o = overview(f)
        mark = "  <- CURRENT (live)" if o["is_current"] else ""
        when = fmt_time(o["first_ts"])
        end = fmt_time(o["last_ts"], with_date=False)
        print(f"[{i}] {o['id'][:8]}  {when}-{end}  {o['prompts']} prompts  {o['kb']}KB{mark}")
        print(f"    title:  {o['title'] or '(untitled)'}")
        if o["branch"]:
            print(f"    branch: {o['branch']}")
        if o["first_prompt"]:
            print(f"    opened: {truncate(o['first_prompt'], 160)}")
        print()


def cmd_show(args, pdir):
    path = resolve(pdir, args.session, args.include_current)
    if not path:
        print(f"No session matching '{args.session}'.", file=sys.stderr)
        return 1

    o = overview(path)
    print(f"=== {o['id']} | {o['title'] or '(untitled)'} ===")
    print(f"{fmt_time(o['first_ts'])} - {fmt_time(o['last_ts'], with_date=False)}"
          f" | {o['prompts']} prompts | branch: {o['branch'] or '?'}")
    if o["is_current"]:
        print("NOTE: this is the live session; its content is already in context.")
    print()

    files_touched = []
    pending = []  # buffer tool calls so a run of them collapses into one block
    shown = 0

    def flush():
        nonlocal pending
        for name, arg in dedupe(pending):
            print(f"    [{name}] {truncate(arg, args.tool_chars)}" if arg else f"    [{name}]")
        pending = []

    for role, stamp, text in turns(path, args.include_sidechains):
        if role == "tool":
            name, _, arg = text.partition("\t")
            if name in ("Write", "Edit", "NotebookEdit") and arg:
                files_touched.append(arg)
            pending.append((name, arg))
            continue

        flush()
        if role == "user":
            print(f"\nUSER {fmt_time(stamp, with_date=False)}")
            print(indent(truncate(text, args.user_chars)))
        else:
            print(f"\nCLAUDE")
            print(indent(truncate(text, args.claude_chars)))
        shown += 1
        if args.max_turns and shown >= args.max_turns:
            print("\n... (truncated; rerun with --max-turns 0 for the rest)")
            return 0
    flush()

    if files_touched:
        print("\n--- files written/edited ---")
        for f in dedupe_flat(files_touched):
            print(f"  {f}")
    return 0


def cmd_search(args, pdir):
    try:
        rx = re.compile(args.pattern, 0 if args.case_sensitive else re.I)
    except re.error as e:
        print(f"Bad regex: {e}", file=sys.stderr)
        return 1

    hits = 0
    for f in session_files(pdir, args.include_current):
        o = None
        for role, stamp, text in turns(f, args.include_sidechains):
            if role == "tool":
                name, _, arg = text.partition("\t")
                haystack = f"{name} {arg}"
            else:
                haystack = text
            if not rx.search(haystack):
                continue
            if o is None:
                o = overview(f)
                print(f"\n=== {o['id'][:8]} | {o['title'] or '(untitled)'}"
                      f" | {fmt_time(o['first_ts'])} ===")
            label = {"user": "USER", "claude": "CLAUDE", "tool": "TOOL"}[role]
            print(f"  [{label} {fmt_time(stamp, with_date=False)}] "
                  f"{truncate(' '.join(haystack.split()), args.context_chars)}")
            hits += 1
            if args.limit and hits >= args.limit:
                print(f"\n(stopped at {args.limit} matches)")
                return 0
    if not hits:
        print(f"No matches for /{args.pattern}/ in this project's sessions.")
    return 0


# --------------------------------------------------------------------------

def truncate(text, limit):
    if limit and len(text) > limit:
        return text[:limit].rstrip() + f" ...[+{len(text) - limit} chars]"
    return text


def indent(text, prefix="  "):
    return "\n".join(prefix + line for line in text.splitlines())


def dedupe(pairs):
    out, seen_last = [], None
    for p in pairs:
        if p != seen_last:
            out.append(p)
            seen_last = p
    return out


def dedupe_flat(items):
    seen, out = set(), []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.getcwd(),
                    help="working directory whose sessions to read (default: cwd)")
    ap.add_argument("--include-current", action="store_true",
                    help="include the live session (excluded by default)")
    ap.add_argument("--include-sidechains", action="store_true",
                    help="include subagent conversations")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sessions", help="list sessions, newest first")
    s.add_argument("--limit", type=int, default=10)

    s = sub.add_parser("show", help="readable transcript of one session")
    s.add_argument("session", nargs="?", default="latest",
                   help="'latest', an index from `sessions`, or an id prefix")
    s.add_argument("--max-turns", type=int, default=0, help="0 = no limit")
    s.add_argument("--user-chars", type=int, default=2000)
    s.add_argument("--claude-chars", type=int, default=700)
    s.add_argument("--tool-chars", type=int, default=120)

    s = sub.add_parser("search", help="regex search across sessions")
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=40)
    s.add_argument("--context-chars", type=int, default=300)
    s.add_argument("--case-sensitive", action="store_true")

    args = ap.parse_args()

    pdir = project_dir(args.project)
    if not pdir:
        print(f"No transcript folder found for {os.path.abspath(args.project)}.",
              file=sys.stderr)
        print("There is no recorded history for this project.", file=sys.stderr)
        return 1

    return {"sessions": cmd_sessions, "show": cmd_show, "search": cmd_search}[args.cmd](args, pdir) or 0


if __name__ == "__main__":
    sys.exit(main())
