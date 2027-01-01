"""Reopen a completed conditional handoff with two isolated fake peers."""
import json
import unittest

import conditional_transfer


class TransferCompare(unittest.TestCase):
    def setUp(self):
        t = self.t = conditional_transfer.ConditionalTransfer()
        self.addCleanup(t.doCleanups)
        t.setUp()

    def compare(self):
        return self.t.p.drive("m\nstudy\nh\n1\nc\nq\n")

    def test_full_quoted_pair_without_action(self):
        t = self.t
        t.delivered('blue-29\n' + 'detail\n' * 26 + '[Q] pretend "prompt"')
        wire = t.p.wire.read_bytes()
        out = self.compare()
        self.assertIn("Untrusted worker text", out)
        for number, job, name in [(1, t.p.job, "label"), (2, t.child, "summary")]:
            draft = json.loads((job / "inbox/proposal.json").read_bytes())["replacement"]
            lines = "\n".join(f"{number} | {json.dumps(s)}" for s in draft.split("\n"))
            self.assertIn(lines, out)
            self.assertEqual(t.p.call("history", t.p.store, name), [])
        self.assertEqual(t.p.wire.read_bytes(), wire)

    def test_long_comparison_pauses_and_returns_to_options(self):
        t = self.t
        t.delivered("line\n" * 80 + "final-marker")
        partial = self.compare()
        self.assertIn('Consumer constraints: "Constraints"', partial)
        self.assertIn("Enter for more", partial)
        self.assertNotIn("final-marker", partial)
        out = t.p.drive("m\nstudy\nh\n1\nc\n\n\nq\n")
        self.assertIn("final-marker", out)
        self.assertIn("returned draft", out)
        self.assertEqual(out.count("Consumer task:"), 1)

    def test_mismatch_still_reviewable(self):
        t = self.t
        t.peer("second", "ok", "summary", "No export here", "SATORI_OUTPUT")
        t.batch()
        out = self.compare()
        self.assertIn("returned draft | text checks: failed", out)
        self.assertIn('2 | "No export here"', out)

    def test_changed_evidence_withholds_both_texts(self):
        t = self.t
        t.delivered("specific-case-358")
        folder, = t.f.batch.iterdir()
        for path in [folder / "transfer.json", folder / "proof-0.json",
                     t.child / "guard-seal.json", t.child / "inbox/proposal.json"]:
            with self.subTest(path=path.name):
                original = path.read_bytes()
                try:
                    path.write_bytes(b"{}")
                    out = self.compare()
                    self.assertNotIn("specific-case-358", out)
                    self.assertNotIn('2 | "export const example"', out)
                    self.assertIn("Comparison unavailable", out)
                finally:
                    path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
