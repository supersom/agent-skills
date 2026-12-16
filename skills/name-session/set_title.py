import json
import os
import re
import shutil
import sys
from pathlib import Path

title, moniker = sys.argv[1:] if len(sys.argv) == 3 else ("", "")
title = " ".join(title.split())
# Every run of characters other than letters and digits becomes one hyphen
moniker = re.sub(r"[\W_]+", "-", moniker.lower()).strip("-")
session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
if not title or not moniker or not session:
    sys.exit("need a title, a moniker and CLAUDE_CODE_SESSION_ID")

home = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
found = list(home.glob(f"projects/*/{session}.jsonl"))
if len(found) != 1:
    sys.exit(f"expected one transcript for {session}, found {len(found)}")
transcript = found[0]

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
# Beside the transcript, so a status line can find it from transcript_path
transcript.with_suffix(".moniker").write_text(moniker + "\n", encoding="utf-8")
print(f"titled {session}: {title} [{moniker}]")
