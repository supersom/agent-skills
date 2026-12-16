import json
import os
import shutil
import sys
from pathlib import Path

title = " ".join(sys.argv[1].split()) if len(sys.argv) == 2 else ""
session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
if not title or not session:
    sys.exit("need a title argument and CLAUDE_CODE_SESSION_ID")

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
print(f"titled {session}: {title}")
