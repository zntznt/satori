"""Offline revision pull: no provider, execution, merge or new permission."""
import json
import unittest

import intervention


class Brief(unittest.TestCase):
    setUp = intervention.Intervention.setUp
    call = intervention.Intervention.call
    assign = intervention.Intervention.assign
    prepare = intervention.Intervention.prepare
    collect = intervention.Intervention.collect
    register = intervention.Intervention.register
    inventory = intervention.Intervention.inventory
    action = intervention.Intervention.action
    record = intervention.Intervention.record
    preview = intervention.Intervention.preview

    def test_only_requested(self):
        self.action("revision-brief", code=2)
        self.record("keep_draft", "OK")
        self.action("revision-brief", code=2)

    def test_pull_and_return(self):
        self.record("add_context", "PRIVATE NOTE")
        self.record("supply_reference", self.changed)
        request = self.record("request_changes", "Clarify the explanation")
        before = self.inventory()
        brief = self.action("revision-brief")
        self.assertEqual(brief["parent_revision"], self.entry["revision"])
        self.assertEqual(brief["request"], request["token"])
        self.assertEqual(brief["feedback"], request["action"]["text"])
        self.assertIn("review-only example", brief["previous_change"]["after"])
        self.assertEqual(brief["launch"], "not_launched")
        self.assertFalse(brief["authorized"])
        self.assertNotIn("PRIVATE NOTE", json.dumps(brief))
        self.assertNotIn(str(self.tmp), json.dumps(brief))
        self.record("add_context", "later")
        self.assertEqual(self.action("revision-brief"), brief)
        self.assertEqual(self.inventory(), before)
        a = brief["assignment"]
        for key in ("base", "file", "objective", "constraints", "acceptance", "check"):
            self.assertEqual(a[key], self.task[key])
        self.assertEqual(a["id"], "rev-" + request["token"])
        new = self.tmp / "revision.json"
        new.write_text(json.dumps(a))
        self.changed.write_bytes(self.original + b"// revised explanation\n")
        reply = self.call("propose", new, self.changed, "author", "manual", "No execution")
        self.response.write_text(json.dumps(reply))
        self.call("import", self.base, self.assignment, self.response, self.box, code=2)
        self.call("import", self.base, new, self.response, self.box)
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_stale_or_damaged(self):
        self.record("request_changes", "Try again")
        self.target.write_bytes(self.original + b"// drift\n")
        self.action("revision-brief", code=2)
        self.target.write_bytes(self.original)
        (self.job / "collected.json").write_text("{}")
        self.action("revision-brief", code=2)


if __name__ == "__main__":
    unittest.main()
