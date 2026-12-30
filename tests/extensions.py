"""Offline reference pinning and workspace preference tests."""
from hashlib import sha256
import json
import os
import subprocess as sp
import unittest

import dispatch
import intervention
import workspace


class Extensions(unittest.TestCase):
    call = workspace.Workspace.call
    prepare = workspace.Workspace.prepare
    collect = workspace.Workspace.collect
    assign = workspace.Workspace.assign
    inventory = workspace.Workspace.inventory
    register = workspace.Workspace.register
    detail = workspace.Workspace.detail
    action = intervention.Intervention.action
    preview = intervention.Intervention.preview
    record = intervention.Intervention.record

    def setUp(self):
        intervention.Intervention.setUp(self)
        self.file_ref = self.tmp / 'foil "Ω".bin'
        self.file_ref.write_bytes(b"PRIVATE CONTENT\x00\xff")

    def pref(self, *args, code=0):
        return self.call("preference", self.store, *args, code=code)

    def session(self, commands):
        return sp.check_output([dispatch.CLI, "workspace", self.store], input=commands,
                               text=True, timeout=8, env={})

    def test_pinned_not_copied(self):
        before = self.inventory()
        initial = self.detail()
        ref = self.file_ref
        digest = sha256(ref.read_bytes()).hexdigest()
        receipt = self.record("supply_reference", ref)
        initial["situation"]["eligible"].remove("plan_scope_check")  # No longer a fresh review.
        self.assertEqual(receipt["action"]["scope"], "review-only")
        self.assertEqual(self.detail(), initial)
        for status in ("unchanged", "changed", "unavailable"):
            with self.subTest(status=status):
                self.assertEqual(self.action("references"), [
                    dict(path=str(ref), sequence=1, sha256=digest, status=status)])
                self.assertEqual(self.action("history"), [receipt])
                self.assertEqual(self.detail(), initial)
                if status == "unchanged":
                    ref.write_bytes(b"new bytes")
                elif status == "changed":
                    ref.rename(self.tmp / "moved")
        retry = self.action("intervene", "supply_reference", ref, receipt["token"])
        self.assertEqual(retry["status"], "already_recorded")
        self.assertEqual(before, self.inventory())
        for path in self.store.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"PRIVATE CONTENT", path.read_bytes())

    def test_changed_after_preview(self):
        ref = self.file_ref
        token = self.preview("supply_reference", ref)["token"]
        self.assertFalse((self.store / ".history").exists())
        ref.write_bytes(b"Different")
        self.action("intervene", "supply_reference", ref, token, code=2)
        ref.rename(self.tmp / "removed")
        self.action("intervene", "supply_reference", ref, token, code=2)
        self.assertEqual(self.action("history"), [])

    def test_reject_nonregular_and_linked_paths(self):
        alias = self.tmp / "alias"
        alias.symlink_to(self.file_ref)
        directory = self.tmp / "linked"
        directory.symlink_to(self.tmp)
        large = self.tmp / "large"
        with large.open("wb") as f:
            f.truncate(8388609)
        fifo = self.tmp / "pipe"
        os.mkfifo(fifo)
        for path in (alias, directory / self.file_ref.name, self.tmp, "relative", large, fifo):
            self.action("preview-intervention", "supply_reference", path, code=2)
        self.assertEqual(self.action("references"), [])

    def test_scoped_preferences(self):
        initial = self.detail()
        other = self.tmp / "another workspace"
        other.mkdir(mode=0o700)
        default = self.pref()
        self.assertEqual(default, dict(opening_filter="All", source="default", history=[]))
        preview = self.pref("Deferred")["receipt"]
        token = preview["token"]
        self.assertEqual(preview["action"]["scope"], "workspace")
        self.assertEqual(self.pref(), default)
        self.call("preference", other, "Deferred", token, code=2)
        self.pref("Blocked", token, code=2)
        self.pref("Deferred", token)
        self.assertEqual(self.pref("Deferred", token)["status"], "already_recorded")
        self.assertEqual(self.pref()["opening_filter"], "Deferred")
        self.assertEqual(self.pref()["source"], "workspace")
        self.assertEqual(self.call("preference", other), default)
        self.assertIn("Owner workspace  /  Deferred", self.session("q\n"))
        self.assertEqual(self.action("history"), [])
        self.assertEqual(self.detail(), initial)
        reset = self.pref("Reset")["receipt"]
        self.pref("Reset", reset["token"])
        self.assertEqual(self.pref()["source"], "default")
        self.assertIn("Owner workspace  /  All", self.session("q\n"))

    def test_isolated_histories_and_stale_confirmation(self):
        ref = self.preview("supply_reference", self.file_ref)
        stale = self.pref("Blocked")["receipt"]
        actual = self.pref("Answered")["receipt"]
        self.pref("Answered", actual["token"])
        self.pref("Blocked", stale["token"], code=2)
        self.action("intervene", "supply_reference", self.file_ref, ref["token"])
        self.action("preview-intervention", "opening_filter", "Blocked", code=2)
        self.pref("run", code=2)
        self.assertEqual(self.action("history"), [ref])
        self.assertEqual(self.pref()["history"], [actual])
        self.record("defer")
        self.action("preview-intervention", "supply_reference", self.file_ref, code=2)

    def test_menu(self):
        out = self.session(f"p\n3\nno\n1\n5\n{self.file_ref}\nno\nq\n")
        self.assertEqual(out.count("Cancelled."), 2)
        self.assertEqual(self.pref()["history"], [])
        self.assertEqual(self.action("history"), [])
        out = self.session(f"1\n5\n{self.file_ref}\nyes\nf\nb\np\n2\nyes\nq\n")
        self.assertIn("unchanged", out)
        self.assertIn("No copy", out)
        self.assertNotIn("PRIVATE CONTENT", out)
        self.assertNotIn("Token:", out)
        self.assertIn("Owner workspace  /  Needs review", self.session("p\n6\nyes\nq\n"))
        self.assertEqual(self.pref()["source"], "default")

    def test_corrupt_preference(self):
        token = self.pref("Blocked")["receipt"]["token"]
        self.pref("Blocked", token)
        (self.store / ".history/.preferences/1.json").write_text("{}")
        self.pref(code=2)
        self.assertEqual(self.action("history"), [])


if __name__ == "__main__":
    unittest.main()
