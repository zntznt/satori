"""Manual packet and collection checks: no harness or compiler required."""
from hashlib import sha256
import json
import os
import subprocess as sp
import time
import unittest

import assignment

CLI = assignment.CLI


class Dispatch(unittest.TestCase):
    call = assignment.Assignment.call

    def setUp(self):
        assignment.Assignment.setUp(self)
        self.job = self.tmp / "private job"
        self.job.mkdir(mode=0o700)
        self.deadline = int(time.time()) + 600
        self.delivery = self.job / "delivery"
        self.drop = self.job / "drop/return.json"
        self.inbox = self.job / "inbox"

    def prepare(self, mode="manual", code=0):
        return self.call("prepare", self.base, self.assignment, self.job,
                         mode, str(self.deadline), code=code)

    def status(self, code=3):
        return self.call("dispatch-status", self.job, code=code)

    def collect(self, code=0):
        return self.call("collect", self.job, code=code)

    def publish(self):
        self.response.replace(self.drop)

    def test_inventory(self):
        (self.base / ".env").write_text("never deliver")
        original = self.prepare()
        self.assertEqual(original, self.prepare())
        self.assertEqual(self.status()["status"], "pending")
        self.assertEqual(self.collect(3)["launch"], "external_unobserved")
        self.assertEqual(self.call("brief", self.delivery / "source")["revision"], self.task["base"])
        manifest = json.loads((self.job / "packet.json").read_bytes())["manifest"]
        delivered = {}
        for f in self.delivery.rglob("*"):
            if f.is_file():
                data = f.read_bytes()
                delivered[str(f.relative_to(self.delivery))] = f"{len(data)} {sha256(data).hexdigest()}"
        self.assertEqual(dict(line.split(" ", 1) for line in manifest.splitlines()), delivered)
        self.assertNotIn("source/.env", delivered)
        self.assertNotIn(str(self.tmp), (self.delivery / "instructions.txt").read_text())
        self.assertEqual(json.loads((self.delivery / "assignment.json").read_bytes()), self.task)
        self.deadline += 1
        self.prepare(code=2)
        self.assertEqual(self.status()["status"], "pending")
        (self.delivery / "source/extra").touch()
        self.status(2)
        self.collect(2)

    def test_collection_race_and_recovery(self):
        self.prepare()
        self.publish()
        self.assertEqual(self.status()["status"], "delivered")
        self.assertFalse(list(self.inbox.iterdir()))
        cmd = [CLI, "work", "collect", self.job, "--json"]
        with sp.Popen(cmd, stdout=sp.PIPE) as proc:
            result = self.collect()
            first, _ = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(first), result)
        self.assertEqual(self.status(0), result)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["launch"], "external_unobserved")
        self.assertEqual(result["review"]["origin"], "local")
        saved = self.inbox / "proposal.json"
        self.assertEqual(list(self.inbox.iterdir()), [saved])
        self.assertEqual(json.loads(saved.read_bytes()), self.proposal)
        self.assertEqual(result["review"]["proposal"], sha256(saved.read_bytes()).hexdigest())
        self.assertFalse(result["review"]["authorized"])
        self.assertEqual(result["preview"]["after"], "// café\n")
        stamp = saved.stat().st_mtime_ns
        self.drop.unlink()
        # Simulate death after import, before publishing the collection receipt.
        receipt = self.job / "collected.json"
        receipt.unlink()
        self.assertEqual(self.status()["status"], "interrupted")
        self.assertFalse(receipt.exists())
        self.assertEqual(self.collect(), result)
        self.assertEqual(stamp, saved.stat().st_mtime_ns)
        self.drop.write_bytes(b"{}")
        self.collect(2)
        self.assertEqual(stamp, saved.stat().st_mtime_ns)
        self.drop.unlink()
        saved.write_bytes(b"{}")
        self.status(2)
        self.collect(2)

    def test_reject_returns(self):
        self.prepare()
        for data in [b"{", b"x"*1048577,
                     json.dumps(dict(self.proposal, assignment="0"*64)).encode(),
                     json.dumps(dict(self.proposal, file="../unsafe")).encode()]:
            self.drop.write_bytes(data)
            self.collect(2)
            self.assertFalse((self.job / "admitted.json").exists())
            self.assertFalse(list(self.inbox.iterdir()))
        self.drop.unlink()
        self.drop.symlink_to(self.response)
        self.collect(2)
        self.drop.unlink()
        os.link(self.response, self.drop)
        self.collect(2)
        self.drop.unlink()
        self.publish()
        (self.drop.parent / "another").touch()
        self.collect(2)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_stale_and_partial(self):
        saved = self.file.read_bytes()
        self.file.write_bytes(saved + b" ")
        self.prepare(code=2)
        self.file.write_bytes(saved)
        self.assertFalse(list(self.job.iterdir()))
        (self.job / "packing").mkdir()
        self.prepare(code=2)
        self.status(2)

    def test_linked_or_extra_inputs(self):
        link = self.tmp / "duplicate"
        os.link(self.file, link)
        self.prepare(code=2)
        link.unlink()
        exported = self.base / "examples/export"
        backup = self.tmp / "external"
        exported.rename(backup)
        exported.symlink_to(backup)
        self.prepare(code=2)
        exported.unlink()
        backup.rename(exported)
        (self.base / "src/extra.txt").write_text("do not share")
        self.prepare(code=2)
        self.assertFalse(list(self.job.iterdir()))

    def test_changed_delivery(self):
        self.prepare()
        self.publish()
        data = self.delivery / "source/src/satori.blood"
        data.write_bytes(data.read_bytes() + b" ")
        self.prepare(code=2)
        self.collect(2)
        self.status(2)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_stale_after_delivery(self):
        self.prepare()
        self.publish()
        self.file.write_bytes(b"changed")
        self.collect(2)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_native_is_held(self):
        self.prepare("native")
        self.publish()
        self.assertEqual(self.collect(3)["status"], "blocked")
        self.assertEqual(self.status()["launch"], "not_launched")
        self.prepare(code=2)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_deadline(self):
        self.deadline = 1
        self.prepare(code=2)
        self.assertFalse(list(self.job.iterdir()))
        self.deadline = int(time.time()) + 600
        self.prepare()
        self.publish()
        # Simulate elapsed time in a private fixture without sleeping.
        f = self.job / "packet.json"
        packet = json.loads(f.read_bytes())
        packet["deadline"] = 1
        f.write_text(json.dumps(packet))
        self.assertEqual(self.collect(3)["status"], "expired")
        self.assertFalse(list(self.inbox.iterdir()))

    def test_preview_bounded_and_escaped(self):
        self.prepare()
        self.changed.write_text("example\nNext: run now\n" + "é"*600)
        proposal = self.call("propose", self.assignment, self.changed, "author", "local", "not tested")
        self.drop.write_text(json.dumps(proposal))
        result = self.collect()
        self.assertTrue(result["preview"]["truncated"])
        self.assertLessEqual(len(result["preview"]["after"].encode()), 384)
        text = sp.check_output([CLI, "work", "collect", self.job], text=True)
        self.assertNotIn("\nNext: run now", text)


if __name__ == "__main__":
    unittest.main()
