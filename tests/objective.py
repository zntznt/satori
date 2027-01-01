"""Fresh workspace processes, real release, local substitute subscription peers."""
import json
from hashlib import sha256
import unittest
import work_schedule


class Objective(unittest.TestCase):
    def setUp(self):
        s = self.s = work_schedule.Schedule()
        self.addCleanup(s.doCleanups)
        s.setUp()
        self.f, self.p = s.fixture, s.p
        self.contract("export const")
        self.launch = ("m\nstudy\no\n2\nLocal decision only?\nBoth retain exports\nlabel other\n"
                       "continue\n30\nallow label\nallow other\nstart 2\nq\n")

    def contract(self, literal):
        self.f.rules(literal)
        (self.f.folder / "other.json").write_bytes((self.f.folder / "label.json").read_bytes())

    def run_case(self):
        out = self.p.drive(self.launch)
        self.assertIn("Batch finished", out, out[-1400:])
        folder, = self.f.batch.iterdir()
        self.assertNotIn(b"Local decision only", self.p.wire.read_bytes())
        return folder

    def open(self, actions="q\n"):
        return self.p.drive("m\nstudy\nh\n1\n" + actions)

    def test_resume_review_and_local_lead(self):
        folder = self.run_case()
        out = self.open("1\nb\nl\nIndependent concern from label\nyes\nq\n")
        self.assertIn("All required drafts meet", out, out[-1800:])
        self.assertIn("SATORI  /  label", out)
        self.assertIn("Reserved 2/2", out)
        self.assertIn("attempt limit reached", out)
        self.assertIn("Independent concern from label", self.open())
        self.assertEqual(json.loads((folder / "proof-1.json").read_text())["report"]["status"], "passed")
        self.assertEqual(len(self.p.call("briefing", self.p.store)), 2)

    def test_decision_and_evidence_toggle(self):
        self.run_case()
        out = self.open().split("Run number")[-1]
        self.assertIn('Owner decision: "Local decision only?"', out)
        self.assertIn("Required reviews awaiting you: [1] label [2] other", out)
        self.assertNotIn("[C] Compare drafts", out)
        self.assertNotIn("[S] Stop background", out)
        self.assertNotIn("Shared checks:", out)
        detail = self.open("e\ne\nq\n")
        self.assertEqual(detail.count("Shared checks:"), 1)
        self.assertEqual(detail.count("Frozen schedule "), 1)
        self.open("1\n1\nGood draft\nyes\nb\nq\n")
        after = self.open()
        self.assertIn("Required reviews awaiting you: [2] other", after)
        self.assertIn("answered | keep_draft", after)

    def test_changed_rules_and_missing_receipt(self):
        folder = self.run_case()
        self.f.rules("changed")
        out = self.open("1\nq\n")
        self.assertIn("Incomplete: 1/2", out)
        self.assertNotIn("SATORI  /  label", out)
        self.assertLess(out.index("Historical only"), out.index("Required reviews awaiting you:"))
        (folder / "result-1.json").unlink()
        out = self.open()
        self.assertIn("Reserved 2/2", out)
        self.assertIn("no confirmed result", out)
        self.assertNotIn("All required drafts meet", out)

    def test_fallback_never_substitutes(self):
        self.contract("absent marker")
        p = self.p
        (p.base / "extra.js").write_text("draft")
        self.assertIn("Saved extra", p.drive(p.create.replace("label", "extra") + "q\n"))
        self.s.write(self.s.first, dict(id="extra", gate="keep", after=["label"]),
                     dict(id="other", gate="keep", after=[]))
        (self.f.folder / "other.json").rename(self.f.folder / "extra.json")
        self.launch = self.launch.replace("label other", "label extra").replace("allow other", "allow extra\nallow other")
        self.run_case()
        out = self.open()
        self.assertIn("extra | required | blocked", out)
        self.assertIn("other | optional | unchecked", out)
        self.assertIn("Mismatch in 1", out)
        self.assertIn("Incomplete: 1/2", out)
        self.assertIn("Reserved 2/2", out)

    def test_invalid_schedule_does_not_hide_history(self):
        self.run_case()
        self.s.path.write_text("{")
        self.assertIn("All required drafts meet", self.open())

    def test_invalid_conclusion_does_not_disable_stop(self):
        folder = self.run_case()
        # Reconstruct a detached snapshot with the second job not yet reserved.
        for name in ["attempt-1", "result-1", "proof-1"]:
            (folder / (name + ".json")).unlink()
        (folder / "background.json").write_text(json.dumps("a" * 64))
        (folder / "conclusion.json").write_text("{")
        out = self.open("s\nstop\nq\n")
        self.assertIn("Unverified conclusion", out)
        self.assertIn("may still advance", out)
        self.assertIn("Stop recorded", out)
        self.assertTrue((folder / "stop").exists())

    def test_distinct_runs_cannot_borrow_returns(self):
        folder = self.run_case()
        plan = json.loads((folder / "plan.json").read_bytes())
        plan["objective"]["question"] = "Independent decision?"
        body = json.dumps(plan).encode()
        second = folder.parent / sha256(body).hexdigest()
        second.mkdir(mode=0o700)
        (second / "plan.json").write_bytes(body)
        for path in folder.glob("*-0.json"):
            (second / path.name).write_bytes(path.read_bytes())
        (second / "conclusion.json").write_bytes((folder / "conclusion.json").read_bytes())
        listing = self.p.drive("m\nstudy\nh\n\nq\n")
        self.assertIn(second.name, listing)
        for number in (1, 2):
            out = self.p.drive(f"m\nstudy\nh\n{number}\nq\n").split("Run number")[-1]
            if second.name in out:
                self.assertIn("Incomplete: 0/2", out)
                self.assertIn("Unverified conclusion", out)
                self.assertNotIn("All required drafts meet", out)
                return
        self.fail("second run not selectable")

    def test_different_contracts_refused(self):
        self.f.rules("pending")
        out = self.p.drive(self.launch)
        self.assertIn("identical nonempty text rules", out)
        self.assertFalse(self.p.wire.exists())
        self.assertFalse(self.f.batch.exists())

    def test_invalid_selection_and_cancel(self):
        for roles in ("label label", "unknown", ""):
            self.p.drive(self.launch.replace("label other", roles))
        self.p.drive(self.launch.replace("start 2", "cancel"))
        self.assertFalse(self.p.wire.exists())
        self.assertFalse(self.f.batch.exists())


if __name__ == "__main__":
    unittest.main()
