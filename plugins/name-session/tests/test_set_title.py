import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "skills/name-session/set_title.py"


class SetTitle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.transcript = self.home / "projects/demo/abc.jsonl"
        self.transcript.parent.mkdir(parents=True)
        self.transcript.write_text('{"type":"user"}\n')

    def run_script(self, *args, session="abc"):
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(self.home), "CLAUDE_CODE_SESSION_ID": session}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], env=env, capture_output=True, text=True)

    def test_appends_title_and_keeps_backup(self):
        result = self.run_script("--agent", "claude", "--moniker", "My_Short  Name!", "--title", 'a "quoted"\ntitle')
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [json.loads(line) for line in self.transcript.read_text().splitlines()]
        self.assertEqual(lines[0], {"type": "user"})
        self.assertEqual(lines[1]["customTitle"], 'a "quoted" title')
        self.assertEqual(lines[2]["agentName"], 'a "quoted" title')
        self.assertEqual(self.transcript.with_suffix(".moniker").read_text(), "my-short-name\n")
        self.assertEqual((self.home / "session-title-backups/abc.jsonl").read_text(), '{"type":"user"}\n')

    def test_moniker_alone_leaves_the_transcript_alone(self):
        result = self.run_script("--agent", "claude", "--moniker", "m")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.transcript.read_text(), '{"type":"user"}\n')
        self.assertEqual(self.transcript.with_suffix(".moniker").read_text(), "m\n")

    def test_refuses_without_changing_anything(self):
        for moniker, session in (("!", "abc"), ("m", ""), ("m", "missing")):
            result = self.run_script("--agent", "claude", "--moniker", moniker, "--title", "t", session=session)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.transcript.read_text(), '{"type":"user"}\n')
        self.assertFalse(self.transcript.with_suffix(".moniker").exists())


if __name__ == "__main__":
    unittest.main()
