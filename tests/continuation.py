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

        schedules = p.tmp / "owner workspace.schedules"
        schedules.mkdir(mode=0o700)
        checks = p.tmp / "owner workspace.checks"
        checks.mkdir(mode=0o700)
        (schedules / "study.json").write_text(json.dumps(dict(version="work-schedule-v1", jobs=[
            dict(id="label", gate="text", after=[]), dict(id="other", gate="keep", after=["label"])])))
        (checks / "label.json").write_text(json.dumps(dict(version="text-rules-v1", id="wording",
            checks=[dict(id="word", metric="occurrences", literal="pending", min=1, max=1)])))
        rows = p.call("schedule", p.store, "study")["rows"]
        self.assertEqual([r["status"] for r in rows], ["satisfied", "ready"])
        self.assertEqual(rows[0]["recovered_by"], "label-next")

    def test_menu_defer_and_resume(self):
        p = self.p
        self.stop("interrupted")
        before = p.wire.read_bytes()
        out = p.drive("j\nlabel\nb\nq\n")
        self.assertIn("[C] Create local checkpoint", out)
        self.assertFalse((p.saved / "label-next").exists())
        out = p.drive("j\nlabel\nc\nb\nq\n")
        self.assertIn("[D] Review Codex subscription", out)
        self.assertNotIn("[A] Review paid", out)
        self.assertIn("Left label-next in J", out)
        self.assertEqual(before, p.wire.read_bytes())
        self.assertNotIn("[C] Create local checkpoint", p.drive("j\nlabel\nq\n"))
        p.fake_peer("ok", "label-next")
        out = p.drive("j\nlabel-next\nd\nsend label-next\nq\n")
        self.assertIn("Select label-next in All", out)
        self.assertTrue((p.store / "label-next.json").exists())

    def test_menu_paid(self):
        p, c = self.p, self.c
        self.stop("terminal_failed")
        c.policy["jobs"] = ["label-next"]
        c.save()
        c.route.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=70,
            routes=[dict(provider="deepseek", model="deepseek-flash", capabilities=["edit"], jobs=["label-next"])])))
        p.env["SATORI_DEEPSEEK_API_KEY"] = "offline-test-only"
        out = p.drive("j\nlabel\nc\na\nyes\nq\n")
        self.assertIn("Codex held", out)
        self.assertIn("[A] Review paid", out)
        self.assertIn("Type pay label-next 320000", out)
        self.assertFalse(c.budget()["entries"])
        out = p.drive("j\nlabel-next\na\npay label-next 320000\nq\n")
        self.assertTrue((p.store / "label-next.json").exists(), out[-500:])
        self.assertEqual(c.budget()["held_microusd"], 320000)

    def test_menu_reject_stale_checkpoint(self):
        self.stop("interrupted")
        p = self.p
        p.drive("j\nlabel\nc\nb\nq\n")
        (p.saved / "label-next/checkpoint.json").write_text("{}")
        out = p.drive("j\nlabel-next\nq\n")
        self.assertIn("Checkpoint unavailable", out)
        self.assertNotIn("[D] Review Codex", out)

    def test_overview_recovery(self):
        p = self.p
        self.stop("interrupted")
        before = p.wire.read_bytes()
        out = p.drive("n\nr\nj1\nc\nb\nq\n")
        self.assertIn("[J1] label | Stopped without answer", out)
        self.assertIn("[C] Create local checkpoint", out)
        self.assertNotIn("No situations yet", out)
        page = out.split("Owner workspace  /  ")[-1]
        self.assertIn("Needs review", page)
        self.assertIn("[J1] label-next | Saved successor", page)
        self.assertNotIn("[J1] label |", page)
        self.assertEqual(before, p.wire.read_bytes())
        p.fake_peer("ok", "label-next")
        out = p.drive("J1\nd\nsend label-next\nq\n")
        self.assertIn("Select label-next in All", out)
        page = out.split("Owner workspace  /  ")[-1]
        self.assertNotIn("Interrupted work", page)
        self.assertIn("[1] label-next", page)

    def test_overview_uncertain(self):
        p = self.p
        self.stop("after_ack")
        sent = p.wire.read_bytes()
        out = p.drive("J1\nq\n")
        self.assertIn("[J1] label | Codex failed | inspect evidence; do not retry", out)
        self.assertIn("events/eof", out)
        self.assertNotIn("[C] Create local checkpoint", out)
        self.assertFalse((p.saved / "label-next").exists())
        self.assertEqual(sent, p.wire.read_bytes())

    def test_overview_review_numbers(self):
        p = self.p
        self.stop("terminal_failed")
        p.fake_peer("ok", "other")
        p.drive("j\nother\nd\nsend other\nq\n")
        out = p.drive("1\nq\n")
        self.assertIn("[J1] label |", out)
        self.assertIn("[1] other", out)
        self.assertIn("SATORI  /  other  |", out)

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
        self.assertNotIn("[C] Create local checkpoint", self.p.drive("j\nlabel\nq\n"))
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
