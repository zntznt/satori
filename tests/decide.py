"""Exercise local decision persistence using fresh processes and disposable stores."""
import os
import fcntl
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Decide(unittest.TestCase):
    def test_missing_reason(self):
        for flags in [[], ["--json"]]:
            p = subprocess.run(self.command(self.key, "accept") + flags, cwd=self.work,
                               capture_output=True, timeout=4)
            self.assertEqual(p.returncode, 2)
            self.assertFalse(self.record.exists())

    def test_reader_waits_for_publisher(self):
        self.call(self.key, "accept", "verified")
        fd = os.open(self.store, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with subprocess.Popen(self.command(), cwd=self.work, stdout=subprocess.PIPE) as p:
                try:
                    with self.assertRaises(subprocess.TimeoutExpired):
                        p.wait(timeout=0.2)
                finally:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                output, _ = p.communicate(timeout=4)
                self.assertEqual(json.loads(output)["status"], "close")
        finally:
            os.close(fd)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name) / "private"
        self.store.mkdir(mode=0o700)
        self.owner = self.store / "owner"
        self.owner.write_text("maintainer\n")
        self.work = shutil.copytree(ROOT / "examples/export", Path(temp.name) / "packet")
        self.manifest = self.work / "packet.json"
        self.input = json.loads(self.manifest.read_text())
        # Simulate a fresh comparison in the disposable fixture.
        first, second = self.input["packet"]["evidence"]
        second["snapshot"] = first["snapshot"]
        self.save()
        report = self.call()
        self.assertEqual(report["status"], "review")
        self.key = report["packet"]
        self.record = self.store / (self.key + ".json")

    def save(self):
        self.manifest.write_text(json.dumps(self.input))

    def command(self, *args):
        verb = "decide" if args else "assess"
        return [ROOT / "satori", verb, "--store", self.store, *args, "--json"]

    def call(self, *args, code=0):
        p = subprocess.run(self.command(*args), cwd=self.work, capture_output=True,
                           text=True, timeout=5)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        result = json.loads(p.stdout)
        if code:
            self.assertIn("error", result)
        return result

    def test_restart_and_replay(self):
        args = self.key, "accept", "Compared both outputs"
        original = self.manifest.read_bytes()
        report = self.call(*args)
        self.assertEqual(report["status"], "close")
        self.assertEqual(report["receipt"], dict(actor="maintainer", packet=self.key,
                                                 choice=args[1], reason=args[2]))
        stat = self.record.stat()
        self.assertEqual(self.call(), report)
        self.assertEqual(self.call(*args), report)
        for choice, reason in [("reject", args[2]), ("accept", "changed")]:
            self.call(self.key, choice, reason, code=2)
        self.assertEqual(self.record.stat().st_ino, stat.st_ino)
        self.assertEqual(self.record.stat().st_mtime_ns, stat.st_mtime_ns)
        self.assertEqual(list(self.store.glob("*.json")), [self.record])
        self.assertEqual(original, self.manifest.read_bytes())

    def test_stale_before_and_after(self):
        for name in self.input["packet"]["manifest"].values():
            path = self.work / name
            data = path.read_bytes()
            path.write_bytes(data + b"!")
            self.assertIn("stale", self.call(self.key, "accept", "checked", code=2)["error"])
            self.assertFalse(self.record.exists())
            path.write_bytes(data)
        self.call(self.key, "reject", "insufficient explanation")
        self.assertEqual(self.call()["status"], "rejected")
        self.input["packet"]["evidence"][0]["id"] = "new-report"
        self.save()
        self.assertEqual(self.call()["status"], "review")
        self.call(self.key, "accept", "old key", code=2)
        self.assertEqual(json.loads(self.record.read_text())["choice"], "reject")

    def test_pending_incomplete_and_invalid(self):
        for choice, reason in [("yes", "no"), ("accept", " "), ("reject", "x" * 1025)]:
            self.call(self.key, choice, reason, code=2)
        for field, value in [("pending", True), ("evidence", [])]:
            p = self.input["packet"]
            old = p[field]
            p[field] = value
            self.save()
            self.call(self.call()["packet"], "accept", "not ready", code=2)
            p[field] = old
        self.assertEqual(list(self.store.iterdir()), [self.owner])

    def test_owner_and_store(self):
        self.store.chmod(0o755)
        self.call(self.key, "reject", "no", code=2)
        self.store.chmod(0o700)
        self.owner.write_text("worker")
        self.call(self.key, "accept", "no", code=2)
        self.owner.write_text("maintainer")
        self.input["decision"] = dict(actor="maintainer", choice="accept", packet=self.key)
        self.save()
        self.call(code=2)
        self.call(self.key, "accept", "embedded", code=2)
        self.assertFalse(self.record.exists())

    def test_corrupt_record(self):
        self.record.write_text("{")
        self.call(code=2)
        self.call(self.key, "accept", "checked", code=2)
        self.assertEqual(self.record.read_text(), "{")

    def test_interrupted_stage(self):
        stage = self.store / ".satori-decision.tmp"
        stage.write_text("{")
        self.assertEqual(self.call()["status"], "review")
        self.call(self.key, "accept", "first")
        first = self.record.read_bytes()
        # Model death between publishing the link and removing the staging name.
        stage.hardlink_to(self.record)
        self.input["packet"]["evidence"][0]["id"] = "another"
        self.save()
        self.call(self.call()["packet"], "reject", "second")
        self.assertEqual(self.record.read_bytes(), first)

    def test_race(self):
        def start(choice):
            return subprocess.Popen(self.command(self.key, choice, "race"), cwd=self.work,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with start("accept") as a, start("reject") as b:
            outputs = [p.communicate(timeout=5) for p in (a, b)]
            self.assertEqual(sorted([a.returncode, b.returncode]), [0, 2], outputs)
            self.assertEqual(json.loads(outputs[0 if a.returncode == 0 else 1][0]), self.call())


if __name__ == "__main__":
    unittest.main()
