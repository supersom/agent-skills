import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path


def name_claude(moniker, title):
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session:
        sys.exit("CLAUDE_CODE_SESSION_ID is not set")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    found = list(home.glob(f"projects/*/{session}.jsonl"))
    if len(found) != 1:
        sys.exit(f"expected one transcript for {session}, found {len(found)}")
    transcript = found[0]

    if title:
        backups = home / "session-title-backups"
        backups.mkdir(mode=0o700, exist_ok=True)
        shutil.copy2(transcript, backups / transcript.name)
        # Undocumented format, copied from the entries /rename leaves in transcripts.
        entries = (
            {"type": "custom-title", "customTitle": title, "sessionId": session},
            {"type": "agent-name", "agentName": title, "sessionId": session},
        )
        with transcript.open("a", encoding="utf-8") as f:
            f.write("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries))
    return transcript


def name_codex(moniker, title):
    thread = os.environ.get("CODEX_THREAD_ID", "")
    if not thread:
        sys.exit("CODEX_THREAD_ID is not set")
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    found = list(home.glob(f"sessions/*/*/*/rollout-*-{thread}.jsonl"))
    if title:
        set_codex_name(thread, title)
    return found[0] if len(found) == 1 else None


def set_codex_name(thread, title):
    server = subprocess.Popen(
        ["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    )
    timer = threading.Timer(30, server.kill)
    timer.start()

    def send(message):
        server.stdin.write(json.dumps(message) + "\n")
        server.stdin.flush()

    def call(number, method, params):
        send({"id": number, "method": method, "params": params})
        for line in server.stdout:
            reply = json.loads(line)
            if reply.get("id") == number:
                if "error" in reply:
                    sys.exit(f"codex {method} failed: {reply['error'].get('message')}")
                return
        sys.exit(f"codex app-server gave no reply to {method}")

    try:
        call(1, "initialize", {"clientInfo": {"name": "name-session", "version": "0.3.0"}})
        send({"method": "initialized"})
        call(2, "thread/name/set", {"threadId": thread, "name": title})
    finally:
        timer.cancel()
        server.kill()
        server.wait()


parser = argparse.ArgumentParser()
parser.add_argument("--agent", required=True, choices=("claude", "codex"))
parser.add_argument("--moniker", required=True)
parser.add_argument("--title", default="", help="leave out to keep the current title")
args = parser.parse_args()

title = " ".join(args.title.split())
# Every run of characters other than letters and digits becomes one hyphen
moniker = re.sub(r"[\W_]+", "-", args.moniker.lower()).strip("-")
if not moniker:
    sys.exit("the moniker needs at least one letter or digit")

record = {"claude": name_claude, "codex": name_codex}[args.agent](moniker, title)
if record:
    # Beside the session record, so a status line can find it from that path
    record.with_suffix(".moniker").write_text(moniker + "\n", encoding="utf-8")
print(f"title: {title or 'unchanged'}; moniker: {moniker}{'' if record else ' (not saved: no session file)'}")
