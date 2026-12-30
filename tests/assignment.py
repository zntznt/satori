"""Data-only worker exchange. No compiler, harness or build grants."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"


class Assignment(unittest.TestCase):
    def call(self, *args, code=0):
        p = sp.run([CLI, "work", *args, "--json"], cwd=self.tmp,
                   env={"PATH": "/nonexistent"}, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, code, (p.stdout[:250], p.stderr[:250]))
        return json.loads(p.stdout)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.base = self.tmp / "original checkout"
        shutil.copytree(ROOT / "src", self.base / "src")
        shutil.copytree(ROOT / "examples/export", self.base / "examples/export")
        shutil.copyfile(ROOT / "package.blood", self.base / "package.blood")
        self.box = self.tmp / "owner"
        self.box.mkdir(mode=0o700)
        self.assignment = self.tmp / "task.json"
        self.response = self.tmp / "return.json"
        self.file = self.base / "src/satori.blood"
        self.changed = self.tmp / "worker.blood"
        self.changed.write_bytes(self.file.read_bytes() + "// café\n".encode())
        self.task = self.call("assign", self.base, "digest-1")
        self.assignment.write_text(json.dumps(self.task, sort_keys=True))
        self.proposal = self.call("propose", self.assignment, self.changed,
                                  "worker-1", "local", "Not tested")
        self.response.write_text(json.dumps(self.proposal))

    def receive(self, code=0):
        return self.call("import", self.base, self.assignment, self.response, self.box, code=code)

    def test_exchange(self):
        before = self.file.read_bytes()
        self.assertNotIn(str(self.tmp), self.assignment.read_text())
        self.assertEqual(self.task["base"], self.call("brief", self.base)["revision"])
        review = self.receive()
        self.assertEqual(review["status"], "review")
        self.assertFalse(review["verified"] or review["authorized"])
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(review["base"], self.task["base"])
        copy = self.tmp / "independent"
        shutil.copytree(self.base, copy)
        shutil.copyfile(self.changed, copy / review["file"])
        self.assertEqual(review["candidate"], self.call("brief", copy)["revision"])
        stored = self.box / "proposal.json"
        self.assertEqual(list(self.box.iterdir()), [stored])
        self.assertEqual(json.loads(stored.read_bytes()), self.proposal)
        self.assertEqual(sha256(stored.read_bytes()).hexdigest(), review["proposal"])
        stamp = stored.stat().st_mtime_ns
        self.assertEqual(self.receive(), review)
        self.assertEqual(stored.stat().st_mtime_ns, stamp)
        self.response.write_text(json.dumps(dict(self.proposal, author="another")))
        self.receive(2)
        self.assertEqual(json.loads(stored.read_bytes()), self.proposal)

    def test_bad_return(self):
        for delta in (dict(file="../other"), dict(base="0"*64), dict(assignment="f"*64),
                      dict(authorized=True), dict(command="anything"), dict(author=""),
                      dict(origin="../worker"), dict(evidence=" "), dict(replacement="changed"),
                      dict(digest="0"*64), dict(version="v2")):
            with self.subTest(delta=delta):
                self.response.write_text(json.dumps(dict(self.proposal, **delta)))
                self.receive(2)
        self.response.write_text("{")
        self.receive(2)
        self.assertFalse(list(self.box.iterdir()))

    def test_stale_or_unrelated(self):
        for delta in (dict(id="another"), dict(constraints="none"), dict(check="other")):
            self.assignment.write_text(json.dumps(dict(self.task, **delta)))
            self.receive(2)
        self.assignment.write_text(json.dumps(self.task))
        (self.base / "package.blood").write_text("changed")
        self.receive(2)
        self.assertFalse(list(self.box.iterdir()))

    def test_unchanged_or_oversized(self):
        same = self.call("propose", self.assignment, self.file, "me", "local", "None")
        self.response.write_text(json.dumps(same))
        self.receive(2)
        self.changed.write_bytes(b"x" * 131073)
        self.call("propose", self.assignment, self.changed, "me", "local", "None", code=2)
        self.assertFalse(list(self.box.iterdir()))

    def test_inbox_and_race(self):
        self.box.chmod(0o755)
        self.receive(2)
        self.box.chmod(0o700)
        cmd = [CLI, "work", "import", self.base, self.assignment, self.response, self.box, "--json"]
        with sp.Popen(cmd, stdout=sp.PIPE) as p:
            expected = self.receive()
            out, _ = p.communicate(timeout=10)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(out), expected)
        self.call("run", self.box / "proposal.json", self.box, code=2)
        self.assertEqual(len(list(self.box.iterdir())), 1)


if __name__ == "__main__":
    unittest.main()
