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

    def test_changed_card_blocks_submission(self):
        p = self.p
        p.drive(self.ask + "no\nq\n")
        (self.slot / "input/scorecard.json").write_text("different")
        self.assertIn("Reviewer unavailable", p.drive("1\na\nsend opinion\nq\n"))
        self.assertEqual(p.wire.read_bytes(), self.wire)


if __name__ == "__main__":
    unittest.main()
