"""Create, reuse and launch an objective with no hand-authored JSON rules."""
import json
import os
import select
import subprocess
import unittest

import work_schedule


class SharedChecks(unittest.TestCase):
    def setUp(self):
        s = self.s = work_schedule.Schedule()
        self.addCleanup(s.doCleanups)
        s.setUp()
        self.p = s.p
        self.folder = s.fixture.folder
        self.first = self.folder / "label.json"
        self.second = self.folder / "other.json"
        self.setup = "m\nstudy\nt\nlabel other\nexports\nonce export const\nrequire export\nexclude private\nlines 1 2\n\n"

    def test_create_and_launch(self):
        self.folder.rmdir()
        out = self.p.drive(self.setup + "yes\no\n2\nAdopt?\nCheck exports\nlabel other\ncontinue\n30\n"
                           "allow label\nallow other\nstart 2\nh\n1\nq\n")
        self.assertIn("All required drafts meet", out, out[-1500:])
        self.assertEqual(self.first.read_bytes(), self.second.read_bytes())
        self.assertNotEqual(self.first.stat().st_ino, self.second.stat().st_ino)
        self.assertEqual(self.folder.stat().st_mode & 0o077, 0)
        self.assertEqual([c["min"] for c in json.loads(self.first.read_text())["checks"]], [1, 1, 0, 1])

    def test_reuse_preserves_exact_bytes_and_is_idempotent(self):
        self.s.fixture.rules("export const")
        before = self.first.read_bytes() + b"\n"
        self.first.write_bytes(before)
        command = "m\nstudy\nt\nlabel other\n@label\n"
        self.assertIn("Shared checks saved", self.p.drive(command + "yes\nq\n"))
        self.assertEqual(before, self.second.read_bytes())
        self.assertIn("already match", self.p.drive(command + "q\n"))
        self.assertFalse(self.p.wire.exists())

    def test_blocked_text_gate_points_to_setup(self):
        out = self.p.drive("m\nstudy\no\n1\nq\n")
        self.assertIn("Use T", out)
        self.assertNotIn("Decision to make on return", out)

    def test_preflight_before_disclosures(self):
        self.s.write(dict(id="other", gate="keep", after=[]))
        out = self.p.drive("m\nstudy\no\n1\nQuestion?\nAcceptance\nother\nq\n")
        self.assertIn("Use T", out)
        self.assertNotIn("Type allow", out)
        self.assertNotIn("Batch minutes", out)

    def test_conflict_never_overwrites_or_fills_other_targets(self):
        self.s.fixture.rules("different")
        self.first.rename(self.second)
        before = self.second.read_bytes()
        self.assertIn("Nothing overwritten", self.p.drive(self.setup + "q\n"))
        self.assertEqual(before, self.second.read_bytes())
        self.assertFalse(self.first.exists())
        self.second.unlink()
        self.second.symlink_to(self.folder / "absent")
        self.assertIn("Nothing overwritten", self.p.drive(self.setup + "q\n"))
        self.assertFalse(self.first.exists())
        self.assertTrue(self.second.is_symlink())

    def test_cancel_invalid_and_eof(self):
        for command in [self.setup, self.setup + "no\nq\n",
                        self.setup.replace("lines 1 2", "bytes 8 2"),
                        self.setup.replace("label other", "label label"),
                        self.setup.replace("label other", "other unknown")]:
            self.p.drive(command)
            self.assertFalse(self.first.exists())
            self.assertFalse(self.second.exists())
            self.assertFalse(self.p.wire.exists())

    def test_changed_schedule_invalidates_preview(self):
        p = self.p
        with subprocess.Popen([p.release, "workspace", p.store], cwd=p.tmp, env=p.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as child:
            try:
                child.stdin.write(self.setup.encode())
                child.stdin.flush()
                output = b""
                while b"Type yes to save" not in output:
                    self.assertTrue(select.select([child.stdout], [], [], 5)[0])
                    chunk = os.read(child.stdout.fileno(), 4096)
                    self.assertTrue(chunk, output[-500:])
                    output += chunk
                self.s.write(self.s.first)
                out, _ = child.communicate(b"yes\nq\n", timeout=5)
                self.assertIn(b"Setup changed", out)
                self.assertFalse(self.first.exists())
                self.assertFalse(self.second.exists())
            finally:
                if child.poll() is None:
                    child.kill()


if __name__ == "__main__":
    unittest.main()
