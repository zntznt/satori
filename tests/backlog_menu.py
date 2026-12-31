"""Owner edits use the real schedule and fake subscription peers."""
import json
import os
import select
import subprocess
import unittest

import work_batch


class Editor(unittest.TestCase):
    first = "a\nlabel\nkeep\n\nyes\n"
    second = "a\nother\nkeep\n\nyes\n"

    def setUp(self):
        f = self.f = work_batch.Batch()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.p = f.p
        self.path = self.p.tmp / "owner workspace.schedules/study.json"

    def edit(self, actions):
        out = self.p.drive("m\nstudy\n" + actions + "b\nq\n")
        self.assertFalse(self.p.wire.exists())
        return out

    def test_live_run_uses_edited_priority(self):
        out = self.edit(self.first + self.second + "m\nother\n1\nyes\n")
        self.assertEqual(out.count("Saved @study."), 3, out[-1300:])
        rows = self.p.call("schedule", self.p.store, "study")["rows"]
        self.assertEqual([r["id"] for r in rows], ["other", "label"])
        # The batch fixture normally expects label first; the editor moved other ahead.
        self.p.fake_peer("ok", "other", "second result")
        out = self.p.drive("w\n@study 1\ncontinue\n30\nallow other\nallow label\nstart 1\nq\n")
        self.assertIn("Attempt limit reached", out)
        self.assertTrue(self.p.wire.exists())
        self.assertFalse((self.p.saved / "label/job/coding-consent.json").exists())

    def test_edges_and_removal(self):
        self.edit(self.first + self.second + "e\nother\ntext\nlabel\nyes\n")
        before = self.path.read_bytes()
        self.assertEqual(json.loads(before)["jobs"][1], dict(id="other", gate="text", after=["label"]))
        out = self.edit("m\nother\n1\nx\nlabel\ne\nother\nkeep\nlabel label\n")
        self.assertEqual(out.count("Not saved."), 3)
        self.assertEqual(self.path.read_bytes(), before)
        self.edit("x\nother\nyes\nx\nlabel\n")
        self.assertEqual(len(json.loads(self.path.read_bytes())["jobs"]), 1)
        self.assertTrue((self.f.other / "packet.json").exists())

    def test_cancel_and_invalid_storage(self):
        self.edit(self.first.replace("yes", "no"))
        self.assertFalse(self.path.parent.exists())
        self.edit(self.first)
        before = self.path.read_bytes()
        self.edit("a\nmissing\na\nlabel\n" + self.second.replace("yes", "no"))
        self.assertEqual(self.path.read_bytes(), before)
        target = self.path.rename(self.path.with_suffix(".old"))
        self.path.symlink_to(target)
        self.edit(self.second)
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(target.read_bytes(), before)

    def test_stale_preview(self):
        self.edit(self.first)
        p = self.p
        with subprocess.Popen([p.release, "workspace", p.store], cwd=p.tmp, env=p.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as child:
            try:
                child.stdin.write(b"m\nstudy\na\nother\nkeep\n\n")
                child.stdin.flush()
                seen = b""
                while b"Type yes to save" not in seen:
                    self.assertTrue(select.select([child.stdout], [], [], 5)[0])
                    chunk = os.read(child.stdout.fileno(), 4096)
                    self.assertTrue(chunk, seen[-500:])
                    seen += chunk
                self.edit("e\nlabel\ntext\n\nyes\n")
                current = self.path.read_bytes()
                out, _ = child.communicate(b"yes\nq\n", timeout=5)
                self.assertIn(b"Backlog changed", out)
                self.assertEqual(self.path.read_bytes(), current)
            finally:
                if child.poll() is None:
                    child.kill()


if __name__ == "__main__":
    unittest.main()
