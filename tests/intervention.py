"""Owner-only actions against actual collected manual jobs. No inference."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
import subprocess as sp
import unittest

import dispatch
import workspace


class Intervention(unittest.TestCase):
    call = workspace.Workspace.call
    prepare = workspace.Workspace.prepare
    collect = workspace.Workspace.collect
    assign = workspace.Workspace.assign
    inventory = workspace.Workspace.inventory
    register = workspace.Workspace.register
    browse = workspace.Workspace.browse
    detail = workspace.Workspace.detail

    def setUp(self):
        workspace.Workspace.setUp(self)
        self.entry = workspace.Workspace.finish(self)
        self.journal = self.store / ".history/draft"

    def action(self, *args, code=0):
        return self.call(args[0], self.store, "draft", *args[1:], code=code)

    def preview(self, *args):
        result = self.action("preview-intervention", *args)
        self.assertEqual(result["status"], "preview")
        self.assertFalse(result["authorized"])
        return result["receipt"]

    def record(self, *args):
        expected = self.preview(*args)
        response = self.action("intervene", *args, expected["token"])
        self.assertEqual(response, dict(receipt=expected, status="recorded", authorized=False))
        return expected

    def test_nonexecuting_owner_loop(self):
        before = self.inventory()
        initial = self.detail()
        note = ("add_context", "Use the approved baseline.")
        preview = self.preview(*note)
        self.assertEqual(preview["action"]["revision"], self.entry["revision"])
        self.assertEqual(preview["action"]["attention"], "needs_review")
        self.assertFalse((self.store / ".history").exists())
        self.assertEqual(self.action("history"), [])
        self.assertEqual(self.detail(), initial)
        first = self.record(*note)
        initial["situation"]["eligible"].remove("plan_scope_check")  # Planning requires empty history.
        self.assertEqual(self.detail(), initial)
        second = self.record("request_changes", "Missing acceptance evidence")
        self.assertEqual(second["action"]["previous"], first["token"])
        self.assertEqual(self.action("history"), [first, second])
        row, = self.browse()
        self.assertEqual(row["attention"], "answered")
        self.assertEqual(row["eligible"], ["add_context", "supply_reference"])
        self.assertIn("request_changes", row["next"])
        self.assertEqual(self.detail()["decision"], initial["decision"])
        repeated = self.action("intervene", *note, first["token"])
        self.assertEqual(repeated["status"], "already_recorded")
        self.assertEqual(self.action("history"), [first, second])
        self.assertEqual(self.inventory(), before)

    def test_keep_is_not_approval(self):
        self.record("keep_draft", "Useful starting point.")
        self.record("add_context", "Still needs verification.")
        detail = self.detail()
        self.assertEqual(detail["situation"]["attention"], "answered")
        self.assertFalse(detail["decision"]["review"]["authorized"])
        self.assertFalse(detail["decision"]["review"]["verified"])
        self.action("preview-intervention", "request_changes", "Different", code=2)
        self.action("preview-intervention", "keep_draft", "Again", code=2)

    def test_defer_resume_and_stale_review(self):
        old = self.preview("keep_draft", "Looks good")
        self.file.write_bytes(self.file.read_bytes() + b"// new revision\n")
        self.action("intervene", "keep_draft", "Looks good", old["token"], code=2)
        self.action("preview-intervention", "add_context", "Wrong base", code=2)
        deferred = self.record("defer")
        row = self.detail(3)["situation"]
        self.assertEqual((row["attention"], row["health"], row["eligible"]),
                         ("deferred", "stale", ["resume"]))
        self.assertEqual(deferred["action"]["attention"], "deferred")
        self.base.rename(self.tmp / "moved")
        self.record("resume")
        row, = self.browse()
        self.assertEqual((row["attention"], row["health"]), ("resolve_blocker", "unavailable"))

    def test_stale_preview_and_conflicting_reuse(self):
        token = self.preview("defer")["token"]
        self.action("intervene", "defer", "Changed", token, code=2)
        self.action("intervene", "keep_draft", "Changed", token, code=2)
        self.record("add_context", "New information")
        self.action("intervene", "defer", token, code=2)
        self.record("defer")
        self.record("resume")
        self.assertEqual(self.detail()["situation"]["attention"], "needs_review")
        self.action("intervene", "defer", token, code=2)
        self.assertEqual(len(self.action("history")), 3)

    def test_invalid_inputs_and_job_drift(self):
        for args in [("unknown",), ("keep_draft",), ("request_changes", "  "),
                     ("add_context", "a"*1537), ("add_context", "x\nNext: run"),
                     ("resume",), ("authorize", "yes")]:
            self.action("preview-intervention", *args, code=2)
        token = self.preview("defer")["token"]
        self.file.write_bytes(self.file.read_bytes() + b"// changed\n")
        self.action("intervene", "defer", token, code=2)
        token = self.preview("defer")["token"]
        (self.job / "collected.json").write_text("{}")
        self.action("intervene", "defer", token, code=2)
        self.assertFalse(self.journal.exists())

    def test_racing_previews(self):
        def confirm(text):
            return sp.run([dispatch.CLI, "work", "intervene", self.store, "draft",
                           "add_context", text, tokens[text], "--json"],
                          env={}, capture_output=True, timeout=10).returncode
        tokens = {t: self.preview("add_context", t)["token"] for t in ("one", "two")}
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(confirm, tokens)), [0, 2])
        self.assertEqual(len(self.action("history")), 1)

    def test_recovery_and_integrity(self):
        first = self.record("defer")
        stage = self.journal / ".satori-event.tmp"
        slot = self.journal / "1.json"
        os.link(slot, stage)
        self.assertEqual(self.action("history"), [first])
        self.record("resume")
        self.assertFalse(stage.exists())
        self.assertEqual(json.loads(slot.read_bytes()), first)
        stage.write_text("partial")
        self.record("add_context", "Recovered")
        self.assertEqual(len(self.action("history")), 3)
        slot.rename(self.journal / "4.json")
        self.action("history", code=2)
        (self.journal / "4.json").rename(slot)
        slot.write_bytes(slot.read_bytes().replace(b"defer", b"allow"))
        self.action("preview-intervention", "defer", code=2)
        self.detail(2)

    def test_historical_replay_and_link_refusal(self):
        self.record("keep_draft", "Looks good")
        self.file.write_bytes(self.file.read_bytes() + b"// changed\n")
        self.assertEqual(self.detail(3)["situation"]["attention"], "resolve_blocker")
        self.assertEqual(len(self.action("history")), 1)
        elsewhere = self.tmp / "elsewhere"
        self.journal.rename(elsewhere)
        self.journal.symlink_to(elsewhere)
        self.action("history", code=2)
        self.action("preview-intervention", "defer", code=2)

    def test_history_limit_reserves_resume_and_disposition(self):
        # Extend a real receipt using the canonical ASCII wire format so the
        # boundary test does not launch hundreds of separate CLI processes.
        receipt = self.record("add_context", "note")
        for sequence in range(2, 126):
            action = dict(receipt["action"], sequence=sequence, previous=receipt["token"])
            data = json.dumps(action, separators=(",", ":")).encode()
            receipt = dict(token=sha256(data).hexdigest(), action=action)
            (self.journal / f"{sequence}.json").write_text(json.dumps(receipt, separators=(",", ":")))
        self.record("defer")
        self.record("resume")
        self.assertEqual(self.browse()[0]["eligible"], ["keep_draft", "request_changes"])
        self.action("preview-intervention", "defer", code=2)
        self.action("preview-intervention", "add_context", "more", code=2)
        self.record("keep_draft", "Reviewed")
        self.assertEqual(self.browse()[0]["eligible"], [])
        self.assertEqual(len(self.action("history")), 128)

    def test_text_preview_and_history(self):
        def run(op, *args):
            return sp.check_output([dispatch.CLI, "work", op, self.store, "draft", *args],
                                   env={}, text=True, timeout=10)
        args = ("request_changes", "See \u202e file")
        preview = run("preview-intervention", *args)
        self.assertIn("No execution", preview)
        self.assertNotIn("\u202e", preview)
        token = preview.split("Token: ")[1].strip()
        self.assertIn("recorded", run("intervene", *args, token))
        self.assertIn("[control]", run("history"))
        self.assertIn("Recorded request_changes", run("situation"))


if __name__ == "__main__":
    unittest.main()
