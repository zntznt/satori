"""No network. Both providers are stand-ins in a disposable workspace."""
import json
import unittest
import deepseek


class Continuation(unittest.TestCase):
    def setUp(self):
        c = self.c = deepseek.DeepSeek()
        self.addCleanup(c.doCleanups)
        c.setUp()
        self.p = c.p
        c.route.unlink()

    def stop(self, mode):
        p = self.p
        p.fake_peer(mode)
        p.drive(p.submit + "q\n")
        self.assertTrue((p.job / "live-turn.json").exists())
        self.assertFalse((p.store / "label.json").exists())

    def test_other_provider(self):
        p, c = self.p, self.c
        self.stop("terminal_failed")
        sent = p.wire.read_bytes()
        old = (p.job / "guard-end.json").read_bytes()
        child = p.call("continue", p.store, "label")
        self.assertFalse(child["authorized"])
        self.assertEqual(child["id"], "label-next")
        p.call("continue", p.store, "label", code=2)
        p.call("checkpoint", p.store, "label", code=2)
        self.assertNotEqual(c.cmd("deepseek", ["label-next", child["key"]], "pay label-next 320000").returncode, 0)
        c.policy["jobs"] = ["label-next"]
        c.save()
        c.route.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=70,
            routes=[dict(provider="deepseek", model="deepseek-flash", capabilities=["edit"], jobs=["label-next"])])))
        r = c.cmd("deepseek", ["label-next", child["key"]], "pay label-next 320000")
        self.assertEqual(r.returncode, 0, r.stdout[-500:])
        self.assertTrue((p.store / "label-next.json").exists())
        self.assertEqual(old, (p.job / "guard-end.json").read_bytes())
        self.assertEqual(sent, p.wire.read_bytes())
        self.assertEqual(c.budget()["held_microusd"], 320000)

    def test_context(self):
        p = self.p
        p.drive(p.submit + "q\n")
        p.drive("1\n1\nOwner note\nyes\ni\nchild\nWrite a guide\nOne paragraph\nMention status\n60\nyes\nq\n")
        p.fake_peer("interrupted")
        p.drive("j\nchild\nd\nsend child\nq\n")
        cp = p.call("continue", p.store, "child")
        data = json.loads((p.saved / cp["id"] / "checkpoint.json").read_text())
        self.assertIn("pending", data["task"]["context"]["text"])
        self.assertNotIn("Owner note", str(data))
        self.assertEqual(data["deadline"], json.loads((p.saved / "child/job/packet.json").read_text())["deadline"])

    def test_stale(self):
        self.stop("interrupted")
        self.p.file.write_text("changed")
        self.blocked()

    def blocked(self):
        self.p.call("continue", self.p.store, "label", code=2)
        self.assertFalse((self.p.saved / "label-next").exists())

    def test_disconnect(self):
        self.stop("after_ack")
        self.blocked()

    def test_answer_seen(self):
        self.stop("failed")
        self.blocked()

    def test_wrong_turn(self):
        self.stop("wrong_turn")
        self.blocked()

    def test_receipt_changed(self):
        self.stop("interrupted")
        (self.p.job / "guard-end.json").write_text("{}")
        self.blocked()


if __name__ == "__main__":
    unittest.main()
