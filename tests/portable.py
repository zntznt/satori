"""Local, no paid route or external provider. Only the fake peer can receive a turn."""
import hashlib
import json
import subprocess
import unittest

import live_turn


class Portable(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        self.assertIn("Saved label", p.drive(p.create + "q\n"))
        self.cp = p.job.parent / "checkpoint.json"
        self.key = p.call("checkpoint", p.store, "label")["key"]
        self.fixture = p.tmp / "completion.json"

    def resume(self, key, reply, code=0):
        p = self.p
        r = subprocess.run([p.release, "work", "resume-checkpoint", p.store, "label", key],
                           input=reply.encode(), env=p.env, capture_output=True, timeout=12)
        self.assertEqual(r.returncode, code, (r.stdout[-400:], r.stderr[-400:]))
        return r.stdout.decode()

    def check(self, before="draft", finish="stop", code=0, **extra):
        edit = dict(id="label", before=before, after="pending", evidence="Offline")
        edit.update(extra)
        choice = dict(index=0, finish_reason=finish,
                      message=dict(role="assistant", content=json.dumps(edit)))
        self.fixture.write_text(json.dumps(dict(object="chat.completion", choices=[choice])))
        return self.p.call("check-response", self.p.store, "label", self.key, self.fixture, code=code)

    def test_portability(self):
        p = self.p
        raw = self.cp.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.key)
        self.assertNotIn(str(p.tmp), raw.decode())
        self.assertNotIn(p.model, raw.decode())
        self.assertFalse(json.loads(raw)["authorized"])
        self.assertEqual(p.call("checkpoint", p.store, "label")["key"], self.key)
        result = self.check()
        self.assertFalse(result["registered"])
        self.assertFalse(p.wire.exists())
        self.assertIn("Cancelled", self.resume(self.key, "cancel\n"))
        self.assertFalse((p.job / "coding-consent.json").exists())
        self.assertIn("Select label in All", self.resume(self.key, "send label\n"))
        actual = json.loads((p.job / "inbox/proposal.json").read_bytes())
        self.assertEqual(actual["digest"], result["draft_digest"])
        self.resume(self.key, "send label\n", 2)
        p.call("checkpoint", p.store, "label", code=2)

    def test_reject_partial_wrong_edit_and_unknown_delivery(self):
        self.check(finish="length", code=2)
        self.check(before="missing", code=2)
        self.check(id="another", code=2)
        self.check(extraneous=True, code=2)
        (self.p.job / "coding-consent.json").write_text("{}")
        self.resume(self.key, "send label\n", 2)
        self.assertFalse(self.p.wire.exists())

    def test_corrupt_checkpoint(self):
        self.resume("0" * 64, "send label\n", 2)
        self.cp.write_text("{}")
        self.resume(self.key, "send label\n", 2)
        self.assertFalse(self.p.wire.exists())

    def test_changed_source(self):
        self.p.file.write_text("changed")
        self.resume(self.key, "send label\n", 2)
        self.assertFalse(self.p.wire.exists())


if __name__ == "__main__":
    unittest.main()
