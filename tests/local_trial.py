"""Offline process-boundary tests. The test double never loads model weights."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"


@unittest.skipUnless(Path("/usr/bin/enosys").is_file(), "Linux enosys required")
class LocalTrial(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.packet = shutil.copytree(ROOT / "examples/export", self.root / "packet")
        self.trial = self.root / "trial"
        self.trial.mkdir(mode=0o700)
        self.exe = self.root / "bin/llama-completion"
        self.exe.parent.mkdir()
        (self.root / "model.gguf").touch()
        self.brief = json.loads(subprocess.check_output([CLI, "preview"], cwd=self.packet))

    def simulate(self, answer, code):
        self.exe.write_text("""#!/usr/bin/python3
import errno, os, socket, sys
assert 'HOME' not in os.environ
assert '--offline' in sys.argv
try:
    socket.socket()
except OSError as err:
    assert err.errno == errno.ENOSYS
else:
    raise AssertionError('socket not blocked')
print(%r)
""" % answer)
        self.exe.chmod(0o700)
        cmd = [CLI, "local-trial", self.root, self.trial]
        r = subprocess.run(cmd, cwd=self.packet, capture_output=True, timeout=6)
        self.assertEqual(r.returncode, code, (r.stdout, r.stderr))
        stored = (self.trial / "local-result.json").read_bytes()
        self.assertEqual(json.loads(r.stdout), json.loads(stored))
        self.assertEqual(json.loads((self.trial / "local-claim.json").read_text()), self.brief)
        self.assertEqual(subprocess.run(cmd, cwd=self.packet, capture_output=True, timeout=6).returncode, 2)
        self.assertEqual((self.trial / "local-result.json").read_bytes(), stored)
        return json.loads(stored)

    def test_recorded_answer_rejected_for_content(self):
        raw = (ROOT / "experiments/local-trial/result.json").read_text()
        answer = json.loads(raw)["answer"]
        self.assertEqual(self.simulate(answer, 3)["verdict"], "unsupported claim")

    def test_correct_move_with_marker(self):
        p = dict(packet=self.brief["packet"], claim="moved", column="name", before=2, after=1)
        r = self.simulate(json.dumps(p) + " [end of text]", 0)
        self.assertEqual(r["verdict"], "corroborated")
        self.assertEqual(r["assessment"], "incomplete")

    def test_no_free_text_repair(self):
        self.assertEqual(self.simulate("extra text [end of text]", 3)["verdict"], "invalid response")

    def test_unreviewed_input_does_not_launch(self):
        (self.packet / "candidate.csv").write_text("name,id\nOther,2\n")
        r = subprocess.run([CLI, "local-trial", self.root, self.trial], cwd=self.packet,
                           capture_output=True, timeout=5)
        self.assertIn("pinned synthetic export", json.loads(r.stdout)["error"])
        self.assertEqual(list(self.trial.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
