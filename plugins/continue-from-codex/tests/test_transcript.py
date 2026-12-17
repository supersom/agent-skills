import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "skills/continue-from-codex/scripts/transcript.py"


def message(role, text, stamp):
    return {"type": "response_item", "timestamp": stamp,
            "payload": {"type": "message", "role": role, "content": [{"type": "input_text", "text": text}]}}


def write_session(home, name, cwd, events, source="cli"):
    path = home / "sessions/2026/01/02" / f"rollout-2026-01-02T10-00-00-{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"type": "session_meta", "payload": {"id": name, "timestamp": "2026-01-02T10:00:00Z",
                                                "cwd": cwd, "originator": "codex_cli", "source": source}}
    path.write_text("".join(json.dumps(e) + "\n" for e in [meta, *events]))


class Transcript(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.project = str(self.home / "project")
        call = {"type": "response_item", "timestamp": "2026-01-02T10:00:03Z",
                "payload": {"type": "function_call", "name": "exec_command", "arguments": json.dumps({"cmd": "git status"})}}
        write_session(self.home, "aaaa1111", self.project, [
            message("user", "# AGENTS.md instructions for the repo", "2026-01-02T10:00:00Z"),
            message("developer", "sandbox rules", "2026-01-02T10:00:00Z"),
            message("user", "add a retry to the uploader", "2026-01-02T10:00:01Z"),
            call,
            message("assistant", "added the retry with backoff", "2026-01-02T10:00:04Z"),
        ])
        write_session(self.home, "bbbb2222", self.project, [message("user", "guardian check", "2026-01-02T10:01:00Z")],
                      source={"subagent": "guardian"})
        write_session(self.home, "cccc3333", str(self.home / "other"), [message("user", "unrelated work", "2026-01-02T10:02:00Z")])

    def run_script(self, *args, project=None):
        env = {**os.environ, "CODEX_HOME": str(self.home)}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "--project", project or self.project, *args],
                              env=env, capture_output=True, text=True)

    def test_sessions_lists_only_this_projects_main_sessions(self):
        out = self.run_script("sessions").stdout
        self.assertIn("aaaa1111", out)
        self.assertIn("add a retry to the uploader", out)
        self.assertNotIn("bbbb2222", out)
        self.assertNotIn("cccc3333", out)
        self.assertIn("bbbb2222", self.run_script("--include-subagents", "sessions").stdout)

    def test_show_keeps_the_conversation_and_drops_boilerplate(self):
        out = self.run_script("show", "latest").stdout
        self.assertIn("add a retry to the uploader", out)
        self.assertIn("added the retry with backoff", out)
        self.assertIn("[exec_command] git status", out)
        self.assertNotIn("AGENTS.md instructions", out)
        self.assertNotIn("sandbox rules", out)

    def test_search_and_unknown_session(self):
        self.assertIn("added the retry", self.run_script("search", "BACKOFF").stdout)
        self.assertIn("No matches", self.run_script("search", "nothing-like-this").stdout)
        result = self.run_script("show", "zzzz")
        self.assertEqual(result.returncode, 1)

    def test_project_without_sessions(self):
        self.assertIn("No Codex sessions recorded", self.run_script("sessions", project=str(self.home / "empty")).stdout)

    def test_never_writes_to_the_codex_folder(self):
        before = sorted(p.relative_to(self.home).as_posix() for p in self.home.rglob("*"))
        self.run_script("sessions")
        self.run_script("show", "latest")
        self.assertEqual(before, sorted(p.relative_to(self.home).as_posix() for p in self.home.rglob("*")))


if __name__ == "__main__":
    unittest.main()
