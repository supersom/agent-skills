import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "skills/session-recall/scripts/transcript.py"


def user(text, stamp, **extra):
    return {"type": "user", "timestamp": stamp, "cwd": "/work/demo", "message": {"content": text}, **extra}


def assistant(blocks, stamp, **extra):
    return {"type": "assistant", "timestamp": stamp, "message": {"content": blocks}, **extra}


class Recall(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name)
        self.cwd = "/work/demo.app"
        self.folder = self.config / "projects" / "-work-demo-app"
        self.folder.mkdir(parents=True)
        self.write("old00000", [
            user("<system-reminder>ignore me</system-reminder>add a retry to the uploader", "2026-01-01T10:00:00Z"),
            assistant([{"type": "text", "text": "Added retry with backoff."},
                       {"type": "tool_use", "name": "Edit", "input": {"file_path": "/work/demo.app/uploader.py"}}], "2026-01-01T10:00:05Z"),
            user("meta line", "2026-01-01T10:00:06Z", isMeta=True),
            assistant([{"type": "text", "text": "side conversation"}], "2026-01-01T10:00:07Z", isSidechain=True),
            {"type": "ai-title", "aiTitle": "Uploader retry", "sessionId": "old00000"},
        ])
        self.write("new11111", [user("now the tests", "2026-01-02T10:00:00Z"),
                                {"type": "ai-title", "aiTitle": "Automatic title"},
                                {"type": "custom-title", "customTitle": "My own title"}])
        self.write("live2222", [user("this is the live session", "2026-01-03T10:00:00Z")])
        os.utime(self.folder / "old00000.jsonl", (9999999999, 9999999999))

    def write(self, name, events):
        (self.folder / f"{name}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    def run_script(self, *args, current="live2222", project=None, **env):
        full = {**os.environ, "CLAUDE_CONFIG_DIR": str(self.config), "CLAUDE_CODE_SESSION_ID": current, **env}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "--project", project or self.cwd, *args],
                              env=full, capture_output=True, text=True)

    def test_sessions_newest_first_without_the_live_one(self):
        out = self.run_script("sessions").stdout
        self.assertNotIn("live2222", out)
        self.assertLess(out.index("new11111"), out.index("old00000"))

    def test_custom_title_wins_over_the_automatic_one(self):
        out = self.run_script("sessions").stdout
        self.assertIn("My own title", out)
        self.assertNotIn("Automatic title", out)
        self.assertIn("Uploader retry", out)

    def test_show_keeps_the_spine_and_drops_noise(self):
        out = self.run_script("show", "old0").stdout
        self.assertIn("add a retry to the uploader", out)
        self.assertIn("Added retry with backoff.", out)
        self.assertIn("[Edit] /work/demo.app/uploader.py", out)
        self.assertIn("--- files written/edited ---", out)
        for noise in ("ignore me", "meta line", "side conversation"):
            self.assertNotIn(noise, out)

    def test_latest_is_the_session_before_the_live_one(self):
        self.assertIn("now the tests", self.run_script("show", "latest").stdout)

    def test_search_and_unknown_session(self):
        self.assertIn("backoff", self.run_script("search", "BACKOFF").stdout)
        self.assertIn("No matches", self.run_script("search", "nothing-like-this").stdout)
        self.assertEqual(self.run_script("show", "zzzz").returncode, 1)

    def test_project_without_history(self):
        result = self.run_script("sessions", project="/work/elsewhere")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No transcript folder", result.stderr)

    def test_finds_a_renamed_folder_by_the_recorded_cwd(self):
        self.folder.rename(self.config / "projects" / "-moved-away")
        self.assertIn("old00000", self.run_script("sessions", project="/work/demo").stdout)

    def test_never_writes_to_the_config_folder(self):
        before = sorted(p.relative_to(self.config).as_posix() for p in self.config.rglob("*"))
        self.run_script("sessions")
        self.run_script("show", "latest")
        self.assertEqual(before, sorted(p.relative_to(self.config).as_posix() for p in self.config.rglob("*")))


if __name__ == "__main__":
    unittest.main()
