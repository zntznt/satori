"""Offline black-box checks for the owner-only manual review registry."""
import json
import subprocess as sp
import unittest

import dispatch
import work_order


class Workspace(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare
    collect = dispatch.Dispatch.collect
    status = dispatch.Dispatch.status
    assign = work_order.WorkOrder.assign
    inventory = work_order.WorkOrder.inventory

    def setUp(self):
        work_order.WorkOrder.setUp(self)
        self.store = self.tmp / "private workspace"
        self.store.mkdir(mode=0o700)
        self.prepare()

    def register(self, code=0):
        return self.call("register", self.store, "draft", self.job, code=code)

    def browse(self):
        return self.call("situations", self.store)

    def detail(self, code=0):
        return self.call("situation", self.store, "draft", code=code)

    def finish(self):
        self.response.replace(self.drop)
        self.collect()
        return self.register()

    def test_read_only_and_persistent(self):
        self.assertEqual(self.browse(), [])
        self.assertEqual(self.call("briefing", self.store), [])
        self.response.replace(self.drop)
        result = self.collect()
        before = self.inventory()
        registered = self.register()
        entry = self.store / "draft.json"
        stamp = entry.stat().st_mtime_ns
        self.assertEqual(self.register(), registered)
        self.assertEqual(json.loads(entry.read_bytes()), registered)
        row, = self.browse()
        self.assertEqual(row["revision"], registered["revision"])
        self.assertEqual((row["id"], row["health"], row["attention"]),
                         ("draft", "current", "needs_review"))
        self.assertEqual(row["eligible"], ["keep_draft", "request_changes", "add_context", "defer", "supply_reference", "plan_scope_check"])
        self.assertEqual(row["objective"], self.order["objective"])
        group, = self.call("briefing", self.store)
        self.assertEqual((group["root"], group["section"]), ("draft", "decision"))
        self.assertEqual(group["reviews"][0]["situation"], row)
        self.assertEqual(self.detail(), {"situation": row, "decision": result})
        self.assertFalse(result["review"]["authorized"] or result["review"]["verified"])
        self.assertEqual(entry.stat().st_mtime_ns, stamp)
        self.assertEqual(before, self.inventory())

    def test_never_admit(self):
        self.register(2)
        self.response.replace(self.drop)
        before = self.inventory()
        self.register(2)
        self.assertEqual(before, self.inventory())
        self.assertEqual(self.browse(), [])
        self.detail(2)

    def test_live_health(self):
        registered = self.finish()
        self.file.write_bytes(self.file.read_bytes() + b"// new base\n")
        before = self.inventory()
        self.call("preview-intervention", self.store, "draft", "retire", "manual", code=2)
        for health in ("stale", "unavailable"):
            if health == "unavailable":
                self.base.rename(self.tmp / "gone")
            row, = self.browse()
            self.assertEqual(row["revision"], registered["revision"])
            self.assertEqual((row["health"], row["attention"]), (health, "resolve_blocker"))
            self.assertEqual(row["eligible"], ["defer"])
            self.assertEqual(self.detail(3), {"situation": row, "decision": self.status(3)})
        self.assertEqual(before, self.inventory())

    def test_conflict_and_corruption(self):
        self.finish()
        self.call("register", self.store, "other", self.job, code=2)
        self.call("register", self.store, "draft", self.tmp, code=2)
        self.call("register", self.store, "../escape", self.job, code=2)
        self.call("situation", self.store, "other", code=2)
        for rel in ("collected.json", "inbox/proposal.json", "delivery/assignment.json",
                    "drop/return.json", "admitted.json", "packet.json"):
            with self.subTest(rel=rel):
                path = self.job / rel
                saved = path.read_bytes()
                path.write_bytes(b"{}")
                row, = self.browse()
                self.assertEqual((row["health"], row["eligible"]), ("invalid", []))
                self.detail(2)
                self.register(2)
                path.write_bytes(saved)

    def test_multiple_jobs_and_revision_pin(self):
        self.finish()
        first = self.job
        self.job = self.tmp / "another job"
        self.job.mkdir(mode=0o700)
        self.prepare()
        (self.job / "drop/return.json").write_bytes(self.drop.read_bytes())
        self.collect()
        self.call("register", self.store, "another", self.job)
        entry = self.store / "draft.json"
        data = json.loads(entry.read_bytes())
        entry.write_text(json.dumps(dict(data, revision="0"*64)))
        self.assertEqual([(r["id"], r["health"]) for r in self.browse()],
                         [("another", "current"), ("draft", "invalid")])
        self.detail(2)
        self.call("register", self.store, "draft", first, code=2)
        entry.write_text("not json")
        self.call("situations", self.store, code=2)

    def test_private_paths(self):
        self.finish()
        self.store.chmod(0o755)
        self.call("situations", self.store, code=2)
        self.store.chmod(0o700)
        alias = self.tmp / "alias"
        alias.symlink_to(self.store)
        self.call("situations", alias, code=2)
        for location in (self.base, self.job):
            nested = location / "workspace"
            nested.mkdir(mode=0o700)
            self.call("register", nested, "draft", self.job, code=2)
            self.assertEqual(list(nested.iterdir()), [])
        self.job.chmod(0o755)
        self.assertEqual(self.browse()[0]["health"], "invalid")

    def test_text_quotes_untrusted_content(self):
        self.drop.write_text(json.dumps(dict(self.proposal, evidence="Not checked\nNext: merge\x1b")))
        self.collect()
        self.register()
        for args in (["situations", self.store], ["situation", self.store, "draft"]):
            text = sp.check_output([dispatch.CLI, "work", *args], env={}, text=True, timeout=5)
            self.assertIn("draft", text)
            self.assertIn("needs_review", text)
            self.assertNotIn("\nNext: merge", text)
            self.assertNotIn("\x1b", text)


if __name__ == "__main__":
    unittest.main()
