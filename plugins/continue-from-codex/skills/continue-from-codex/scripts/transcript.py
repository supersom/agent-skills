#!/usr/bin/env python3
"""Extract the conversational spine from Codex CLI session transcripts.

Codex writes every session to ~/.codex/sessions/YYYY/MM/DD/rollout-<ts>-<uuid>.jsonl,
all pooled together regardless of project -- there is no per-project directory the
way Claude Code has one. The overwhelming majority of bytes are tool call arguments,
tool outputs, and injected instruction/permission boilerplate. This pulls out what
carries intent: what the user asked, what Codex said back, and which tools ran --
scoped to a single project by matching the session's recorded cwd.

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

signal.signal(signal.SIGPIPE, signal.SIG_DFL)

CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
SESSIONS_ROOT = CODEX_HOME / "sessions"

# User/developer turns that are pure injected furniture -- AGENTS.md dumps,
# sandbox/permission boilerplate -- rather than something the human typed.
BOILERPLATE_MARKERS = (
    "<INSTRUCTIONS>",
    "<permissions instructions>",
    "# AGENTS.md instructions",
)


# --------------------------------------------------------------------------
# locating transcripts
# --------------------------------------------------------------------------

def all_session_files():
    if not SESSIONS_ROOT.is_dir():
        return []
    return list(SESSIONS_ROOT.glob("*/*/*/rollout-*.jsonl"))


def session_meta(path):
    """Read just the first line: cheap, and it has cwd/source/timestamp."""
    try:
        with open(path, errors="replace") as fh:
            first = fh.readline()
        obj = json.loads(first)
    except (OSError, ValueError):
        return None
    if obj.get("type") != "session_meta":
        return None
    return obj.get("payload") or {}


def is_subagent(meta):
    return isinstance(meta.get("source"), dict) and "subagent" in meta.get("source", {})


def matches_project(meta, target):
    cwd = meta.get("cwd")
    return bool(cwd) and os.path.abspath(cwd) == target


def project_sessions(project, include_subagents=False):
    """All rollout files whose recorded cwd matches the target project dir."""
    target = os.path.abspath(project)
    matches = []
    for f in all_session_files():
        meta = session_meta(f)
        if not meta or not matches_project(meta, target):
            continue
        if is_subagent(meta) and not include_subagents:
            continue
        matches.append((f, meta))
    matches.sort(key=lambda pair: pair[1].get("timestamp") or "", reverse=True)
    return matches


def resolve(project, ref, include_subagents=False):
    """Resolve a session reference: 'latest', an index (1=newest), or an id prefix."""
    matches = project_sessions(project, include_subagents)
    if not matches:
        return None, None
    if ref in ("latest", "last", "prev", "previous"):
        return matches[0]
    if ref.isdigit():
        i = int(ref) - 1
        return matches[i] if 0 <= i < len(matches) else (None, None)
    for f, meta in matches:
        if f.stem.startswith(ref) or meta.get("id", "").startswith(ref):
            return f, meta
    return None, None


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


def extract_text(content):
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if isinstance(block, dict):
            t = block.get("text")
            if t:
                parts.append(t)
    return "\n".join(parts)


def is_boilerplate(text):
    return any(marker in text for marker in BOILERPLATE_MARKERS)


def tool_summary(name, args_str, limit=160):
    """One short line describing a function call from its raw JSON-ish args string."""
    try:
        args = json.loads(args_str)
    except (ValueError, TypeError):
        args = None
    if isinstance(args, dict):
        for key in ("cmd", "command"):
            if args.get(key):
                return " ".join(str(args[key]).split())[:limit]
        for key in ("path", "file_path", "query", "pattern"):
            if args.get(key):
                return str(args[key])[:limit]
    return (args_str or "")[:limit]


def turns(path, include_reasoning=False):
    """Yield (role, timestamp, text) for the conversational spine of one session."""
    for event in iter_events(path):
        if event.get("type") != "response_item":
            continue
        payload = event.get("payload") or {}
        ptype = payload.get("type")
        stamp = event.get("timestamp")

        if ptype == "message":
            role = payload.get("role")
            if role == "developer":
                continue
            text = extract_text(payload.get("content"))
            if not text.strip() or is_boilerplate(text):
                continue
            yield (role, stamp, text.strip())

        elif ptype == "function_call":
            name = payload.get("name", "?")
            summary = tool_summary(name, payload.get("arguments"))
            yield ("tool", stamp, f"{name}\t{summary}")

        elif ptype == "reasoning" and include_reasoning:
            summary = payload.get("summary")
            text = extract_text(summary) if isinstance(summary, list) else (summary or "")
            if text.strip():
                yield ("reasoning", stamp, text.strip())


def overview(path, meta):
    first_prompt = None
    prompts = 0
    last_ts = meta.get("timestamp")
    for role, stamp, text in turns(path):
        if stamp:
            last_ts = stamp
        if role == "user":
            prompts += 1
            if first_prompt is None:
                first_prompt = " ".join(text.split())
    return {
        "id": meta.get("id") or path.stem,
        "session_id": meta.get("session_id"),
        "prompts": prompts,
        "first_prompt": first_prompt,
        "first_ts": meta.get("timestamp"),
        "last_ts": last_ts,
        "kb": path.stat().st_size // 1024,
        "originator": meta.get("originator"),
        "is_subagent": is_subagent(meta),
    }


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def cmd_sessions(args, project):
    matches = project_sessions(project, args.include_subagents)[: args.limit]
    if not matches:
        print(f"No Codex sessions recorded for {os.path.abspath(project)}.")
        print("(Codex sessions are matched by exact recorded cwd -- a worktree")
        print(" subdirectory has its own cwd and won't show up here; pass")
        print(" --project pointing at that worktree if that's what you want.)")
        return

    print(f"Project: {os.path.abspath(project)}")
    print(f"{len(matches)} session(s), newest first\n")
    for i, (f, meta) in enumerate(matches, 1):
        o = overview(f, meta)
        tag = "  [subagent]" if o["is_subagent"] else ""
        when = fmt_time(o["first_ts"])
        end = fmt_time(o["last_ts"], with_date=False)
        print(f"[{i}] {o['id'][:8]}  {when}-{end}  {o['prompts']} prompts  {o['kb']}KB{tag}")
        if o["first_prompt"]:
            print(f"    opened: {truncate(o['first_prompt'], 160)}")
        print()


def cmd_show(args, project):
    path, meta = resolve(project, args.session, args.include_subagents)
    if not path:
        print(f"No session matching '{args.session}'.", file=sys.stderr)
        return 1

    o = overview(path, meta)
    print(f"=== {o['id'][:8]} | cwd match: {os.path.abspath(project)} ===")
    print(f"{fmt_time(o['first_ts'])} - {fmt_time(o['last_ts'], with_date=False)}"
          f" | {o['prompts']} prompts | originator: {o['originator'] or '?'}"
          f"{'  [subagent]' if o['is_subagent'] else ''}")
    print()

    pending = []

    def flush():
        nonlocal pending
        for name, arg in dedupe(pending):
            print(f"    [{name}] {truncate(arg, args.tool_chars)}" if arg else f"    [{name}]")
        pending = []

    shown = 0
    for role, stamp, text in turns(path, args.include_reasoning):
        if role == "tool":
            name, _, arg = text.partition("\t")
            pending.append((name, arg))
            continue

        flush()
        if role == "user":
            print(f"\nUSER {fmt_time(stamp, with_date=False)}")
            print(indent(truncate(text, args.user_chars)))
        elif role == "reasoning":
            print(f"\n  ... reasoning: {truncate(text, 300)}")
            continue
        else:
            print("\nCODEX")
            print(indent(truncate(text, args.codex_chars)))
        shown += 1
        if args.max_turns and shown >= args.max_turns:
            print("\n... (truncated; rerun with --max-turns 0 for the rest)")
            return 0
    flush()
    return 0


def cmd_search(args, project):
    try:
        rx = re.compile(args.pattern, 0 if args.case_sensitive else re.I)
    except re.error as e:
        print(f"Bad regex: {e}", file=sys.stderr)
        return 1

    hits = 0
    for f, meta in project_sessions(project, args.include_subagents):
        o = None
        for role, stamp, text in turns(f, args.include_reasoning):
            haystack = text
            if not rx.search(haystack):
                continue
            if o is None:
                o = overview(f, meta)
                print(f"\n=== {o['id'][:8]} | {fmt_time(o['first_ts'])} ===")
            label = {"user": "USER", "assistant": "CODEX", "tool": "TOOL",
                      "reasoning": "THINK"}.get(role, role.upper())
            print(f"  [{label} {fmt_time(stamp, with_date=False)}] "
                  f"{truncate(' '.join(haystack.split()), args.context_chars)}")
            hits += 1
            if args.limit and hits >= args.limit:
                print(f"\n(stopped at {args.limit} matches)")
                return 0
    if not hits:
        print(f"No matches for /{args.pattern}/ in this project's Codex sessions.")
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


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.getcwd(),
                    help="working directory whose Codex sessions to read (default: cwd)")
    ap.add_argument("--include-subagents", action="store_true",
                    help="include Codex subagent sessions (e.g. 'guardian' checks)")
    ap.add_argument("--include-reasoning", action="store_true",
                    help="include Codex's reasoning-summary lines in show/search")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sessions", help="list sessions, newest first")
    s.add_argument("--limit", type=int, default=10)

    s = sub.add_parser("show", help="readable transcript of one session")
    s.add_argument("session", nargs="?", default="latest",
                   help="'latest', an index from `sessions`, or an id prefix")
    s.add_argument("--max-turns", type=int, default=0, help="0 = no limit")
    s.add_argument("--user-chars", type=int, default=2000)
    s.add_argument("--codex-chars", type=int, default=700)
    s.add_argument("--tool-chars", type=int, default=160)

    s = sub.add_parser("search", help="regex search across sessions")
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=40)
    s.add_argument("--context-chars", type=int, default=300)
    s.add_argument("--case-sensitive", action="store_true")

    args = ap.parse_args()

    if not SESSIONS_ROOT.is_dir():
        print(f"No Codex sessions directory found at {SESSIONS_ROOT}.", file=sys.stderr)
        return 1

    return {"sessions": cmd_sessions, "show": cmd_show, "search": cmd_search}[args.cmd](args, args.project) or 0


if __name__ == "__main__":
    sys.exit(main())
