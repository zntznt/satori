"""5E.4E: black-box owner journeys across separate terminal processes."""
import json
import unittest

import dispatch
import terminal
import work_order


class OwnerLoop(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare
    collect = dispatch.Dispatch.collect
    session = terminal.Terminal.session
    history = terminal.Terminal.history
    inventory = work_order.WorkOrder.inventory

    def setUp(self):
        dispatch.Dispatch.setUp(self)
        self.store = self.tmp / "owner workspace"
        self.store.mkdir(mode=0o700)
        self.cmd = [dispatch.CLI, "workspace", self.store]
        self.target = self.base / "src/terminal.blood"
        self.source = self.target.read_text()
        self.old = "No matches. Choose A for all situations."
        self.new = "Nothing matches this filter. Press A to show all reviews."
        self.assertEqual(self.source.count(self.old), 1)
        self.line = self.source[:self.source.index(self.old)].count("\n") + 1
        self.span = f"{self.line}:{self.line}"

    def start(self, outside=False):
        spec = self.tmp / "order.json"
        spec.write_text(json.dumps(dict(
            file="src/terminal.blood",
            objective="Help the owner recover from an empty filter.",
            constraints=f"Only change the message on line {self.line}.",
            acceptance="Explain why the list is empty and which key restores all reviews.")))
        self.assignment.write_text(json.dumps(self.call("assign", self.base, "filter", spec)))
        self.prepare()
        change = self.source.replace(self.old, self.new)
        if outside:
            change += "// unrelated change\n"
        self.changed.write_text(change)
        proposal = self.call("propose", self.assignment, self.changed, "fixture", "manual",
                             "Edited the message. Not tested.")
        self.drop.write_text(json.dumps(proposal))
        self.collect()
        self.before = self.inventory()
        self.attempt = self.store / ".history/.scope-draft"
        out = self.session(f"+\ndraft\n{self.job}\nyes\n1\n6\n{self.span}\nyes\nq\n")
        self.assertIn("Registered draft", out)
        self.assertIn("Allow one scope check", out)
        self.assertEqual(self.progress()["permission"], "none")
        self.assertFalse(self.attempt.exists())

    def permit(self):
        self.session("1\n6\n10\nyes\nq\n")
        self.assertEqual(self.progress()["permission"], "active")
        self.assertFalse(self.attempt.exists())

    def progress(self, code=0):
        return self.call("eligibility", self.store, "draft", code=code)

    def decide(self):
        out = self.session("1\n1\nClearer instructions\nyes\nq\n")
        self.assertIn("Recorded.", out)
        return out

    def test_owner_returns(self):
        self.start()
        self.permit()
        preview = self.session("n\n1\nv\nq\n")
        self.assertIn(self.old, preview)
        self.assertIn(self.new, preview)
        self.assertIn("Keep draft triggers one comparison", preview)
        self.assertFalse(self.attempt.exists())
        self.assertIn("Comparison: pass", self.decide())
        records = self.history()
        self.assertEqual([r["action"]["kind"] for r in records],
                         ["plan_scope_check", "allow_scope_check", "keep_draft"])
        snapshot = self.snapshot()
        out = self.session("s\n1\ne\nh\nq\n")
        self.assertIn("Scope evidence: completed | pass", out)
        self.assertIn("Clearer instructions", out)
        self.assertNotIn("[1] Keep draft", out)
        report = self.progress()
        for field, receipt in zip(("plan", "grant", "decision"), records):
            self.assertEqual(report[field], receipt["token"])
            self.assertIn(receipt["token"], out)
        retry = self.call("intervene", self.store, "draft", "keep_draft",
                          "Clearer instructions", records[-1]["token"])
        self.assertEqual(retry["status"], "already_recorded")
        self.assertEqual(retry["followup"], report)
        self.assertEqual(self.snapshot(), snapshot)
        self.assertEqual(self.inventory(), self.before)
        self.assertEqual(self.target.read_text(), self.source)

    def snapshot(self):
        return {p: (p.stat().st_ino, p.stat().st_mtime_ns, p.read_bytes())
                for p in self.store.rglob("*") if p.is_file()}

    def test_mismatch_is_visible_after_answer(self):
        self.start(outside=True)
        self.permit()
        self.assertIn("Comparison: mismatch", self.decide())
        out = self.session("s\n1\ne\nq\n")
        self.assertIn("answered", out)
        self.assertIn("Protected bytes after the allowed lines differ", out)
        self.assertEqual(self.inventory(), self.before)

    def test_revoked_across_sessions(self):
        self.start()
        self.permit()
        self.session("1\n6\nyes\nq\n")
        self.assertEqual(self.progress()["permission"], "revoked")
        self.decide()
        self.assertIn("Scope evidence: not_started", self.session("1\ne\nq\n"))
        self.assertFalse(self.attempt.exists())

    def test_changes_requested(self):
        self.start()
        self.permit()
        self.session("1\n2\nPlease shorten it\nyes\nq\n")
        self.assertIn("Changes requested", self.session("s\n1\nh\nq\n"))
        self.assertEqual(self.progress()["status"], "revision_requested")
        self.assertFalse(self.attempt.exists())

    def test_stale_before_decision(self):
        self.start()
        self.permit()
        self.target.write_text(self.source + "// changed checkout\n")
        out = self.session("b\n1\nq\n")
        self.assertIn("stale", out)
        self.assertNotIn("[1] Keep draft", out)
        self.assertEqual(self.progress(3)["status"], "blocked")
        self.assertFalse(self.attempt.exists())

    def test_interrupted_reopen(self):
        self.start()
        self.permit()
        self.decide()
        # Fault injection only: reproduce a published claim without a result.
        (self.attempt / "result.json").unlink()
        before = self.snapshot()
        out = self.session("s\n1\ne\nr\nq\n")
        self.assertIn("Comparison: interrupted", out)
        self.assertIn("Attempt reserved; no verified result", out)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
