"""Fresh contained reviewer, fake peer, no real inference."""
import json
import unittest

import live_turn


class Opinion(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        self.assertIn("Registered label.", p.drive(p.create + p.submit + "q\n"))
        self.parent = (p.job / "inbox/proposal.json").read_bytes()
        self.wire = p.wire.read_bytes()
        self.ask = "1\na\nDoes this describe ongoing work?\nyes\n"
        self.revision = json.loads((p.store / "label.json").read_bytes())["revision"]
        self.slot = p.tmp / "owner workspace.opinions" / self.revision
        p.fake_peer("ok", "opinion", "uncertain", "SATORI_PENDING")

    def test_separate_question_and_grant(self):
        p = self.p
        out = p.drive(self.ask + "no\nq\n")
        self.assertIn("Type send opinion", out)
        self.assertEqual(self.wire, p.wire.read_bytes())
        self.assertFalse((self.slot / "job/coding-consent.json").exists())
        out = p.drive("1\na\nsend opinion\nq\n")
        self.assertIn("Model opinion: uncertain", out)
        turns = [m for m in map(json.loads, p.wire.read_text().splitlines()) if m["method"] == "turn/start"]
        self.assertEqual(len(turns), 1)
        task = json.loads(turns[0]["params"]["input"][0]["text"])
        self.assertEqual(json.loads(task["source"]), dict(verdict="SATORI_PENDING",
                         draft=json.loads(self.parent)["replacement"]))
        self.assertNotIn("Rename draft", json.dumps(task))
        self.assertEqual(task["assignment"]["objective"], "Does this describe ongoing work?")
        self.assertEqual((p.job / "inbox/proposal.json").read_bytes(), self.parent)
        self.assertEqual(p.call("history", p.store, "label"), [])
        row, = p.call("briefing", p.store)[0]["reviews"]
        self.assertEqual(row["situation"]["attention"], "needs_review")
        self.assertIn("advisory only", row["advisory"])
        self.assertNotIn("[A] Ask reviewer", p.drive("1\nq\n"))
        p.file.write_text("now stale")
        self.assertNotIn("Model opinion:", p.drive("1\nq\n"))

    def test_reviewer_cannot_edit_the_draft(self):
        p = self.p
        p.fake_peer("ok", "opinion", "changed", "pending")
        out = p.drive(self.ask + "send opinion\nq\n")
        self.assertIn("Invalid reviewer response", out)
        self.assertNotIn("Model opinion:", out)
        self.assertEqual((p.job / "inbox/proposal.json").read_bytes(), self.parent)
        self.assertNotIn("[A] Ask reviewer", p.drive("1\nq\n"))

    def test_guided_revision_replaces_only_child_constraints(self):
        p = self.p
        p.fake_peer("ok", "opinion", "revise", "SATORI_PENDING")
        self.assertIn("[G] Prepare revision", p.drive(self.ask + "send opinion\nq\n"))
        before = p.wire.read_bytes()
        cmd = "1\ng\nMention review state\nreplace\nOnly change the label string\n60\n"
        self.assertIn("Child constraints", p.drive(cmd + "no\nq\n"))
        self.assertFalse((p.saved / "label-rev").exists())
        self.assertIn("Saved label-rev.", p.drive(cmd + "yes\nq\n"))
        child = p.saved / "label-rev/job"
        self.assertEqual(p.wire.read_bytes(), before)
        self.assertFalse((child / "coding-consent.json").exists())
        p.fake_peer("ok", "label-rev", "pending review")
        out = p.drive("j\nlabel-rev\nd\nsend label-rev\nq\n")
        self.assertIn("Registered label-rev.", out)
        task = json.loads(json.loads(p.wire.read_bytes().splitlines()[-1])["params"]["input"][0]["text"])
        self.assertEqual(task["revision"]["feedback"], "Mention review state")
        self.assertEqual(task["assignment"]["constraints"], "Only change the label string")
        self.assertEqual(task["assignment"]["acceptance"], "Use pending")
        self.assertNotIn("Does this describe", json.dumps(task))
        self.assertNotIn("Not run", json.dumps(task))
        self.assertEqual(p.call("history", p.store, "label"), [])
        self.assertEqual((p.job / "inbox/proposal.json").read_bytes(), self.parent)
        group, = p.call("briefing", p.store)
        self.assertEqual(len(group["reviews"]), 2)

    def test_guided_revision_revalidates_reviewer(self):
        p = self.p
        self.assertIn("Saved label-rev.", p.drive(self.ask + "send opinion\ng\nuse\nkeep\n60\nyes\nq\n"))
        child = p.saved / "label-rev/job"
        self.assertEqual(json.loads((child / "revision.json").read_bytes())["feedback"], "Not run")
        self.assertEqual(json.loads((child / "packet.json").read_bytes())["assignment"]["constraints"], "Keep exports")
        wire = p.wire.read_bytes()
        (self.slot / "job/inbox/proposal.json").write_text("{}")
        self.assertIn("Parent review changed", p.drive("j\nlabel-rev\nq\n"))
        self.assertFalse((child / "coding-consent.json").exists())
        self.assertEqual(wire, p.wire.read_bytes())

    def test_positive_finding_has_no_guided_action(self):
        p = self.p
        p.fake_peer("ok", "opinion", "meets", "SATORI_PENDING")
        out = p.drive(self.ask + "send opinion\nq\n")
        self.assertIn("Model opinion: meets", out)
        self.assertNotIn("[G] Prepare", out)

    def test_changed_card_blocks_submission(self):
        p = self.p
        p.drive(self.ask + "no\nq\n")
        (self.slot / "input/scorecard.json").write_text("different")
        self.assertIn("Reviewer unavailable", p.drive("1\na\nsend opinion\nq\n"))
        self.assertEqual(p.wire.read_bytes(), self.wire)


if __name__ == "__main__":
    unittest.main()
