"""5E.4A-B: prior plans and owner decisions, never permission or execution."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess as sp
import unittest

import dispatch
import intervention
import workspace


class Eligibility(unittest.TestCase):
    call = workspace.Workspace.call
    prepare = workspace.Workspace.prepare
    collect = workspace.Workspace.collect
    assign = workspace.Workspace.assign
    inventory = workspace.Workspace.inventory
    register = workspace.Workspace.register
    detail = workspace.Workspace.detail
    action = intervention.Intervention.action
    preview = intervention.Intervention.preview
    browse = workspace.Workspace.browse
    setUp = intervention.Intervention.setUp

    def record(self, *args):
        expected = self.preview(*args)
        result = self.action("intervene", *args, expected["token"])
        if "followup" in result:
            self.assertEqual(result.pop("followup"), self.action("eligibility"))
        else:
            self.assertEqual(self.action("eligibility")["status"], "unplanned")
        self.assertEqual(result, dict(receipt=expected, status="recorded", authorized=False))
        return expected

    def status(self, expected, code=0):
        report = self.action("eligibility", code=code)
        self.assertEqual(report["status"], expected)
        self.assertEqual(report["revision"], self.entry["revision"])
        self.assertEqual(report["decision_eligible"], expected == "decision_met")
        self.assertFalse(report["authorized"])
        self.assertFalse(report["runnable"])
        row, = self.browse()
        self.assertEqual(row, self.detail(code)["situation"])
        if expected == "unplanned":
            self.assertIsNone(row.get("followup"))
        else:
            self.assertEqual(row["followup"], report)
            self.assertEqual(row["next"], report["next"])
        return report

    def test_plan_then_keep(self):
        before = self.inventory()
        self.status("unplanned")
        plan = self.record("plan_scope_check", "1:3")
        self.assertNotIn("plan_scope_check", self.detail()["situation"]["eligible"])
        old = self.status("awaiting_decision")
        self.assertEqual(old["plan"], plan["token"])
        self.assertEqual((old["file"], old["lines"], old["check"]),
                         (self.order["file"], "1:3", "frozen-line-scope-v1"))
        decision = self.record("keep_draft", "Retain this proposal")
        answer = self.status("decision_met")
        self.assertEqual(answer["decision"], decision["token"])
        self.assertEqual(answer["history"], decision["token"])
        note = self.record("add_context", "One more observation")
        self.assertEqual(self.status("decision_met"), dict(answer, history=note["token"]))
        self.assertFalse(self.detail()["decision"]["review"]["authorized"])
        self.assertEqual(before, self.inventory())
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_no_retroactive_plan_or_stale_preview(self):
        token = self.preview("plan_scope_check", "2:4")["token"]
        self.record("keep_draft", "Review only")
        self.action("intervene", "plan_scope_check", "2:4", token, code=2)
        self.action("preview-intervention", "plan_scope_check", "2:4", code=2)
        self.status("unplanned")
        self.assertEqual(len(self.action("history")), 1)

    def test_plan_changes_prior_decision_preview(self):
        token = self.preview("keep_draft", "OK")["token"]
        self.record("plan_scope_check", "3:3")
        self.action("intervene", "keep_draft", "OK", token, code=2)
        self.status("awaiting_decision")
        self.action("preview-intervention", "plan_scope_check", "5:6", code=2)

    def test_revision_requested_and_non_decisions(self):
        self.record("plan_scope_check", "1:1")
        self.record("add_context", "Notes")
        self.record("supply_reference", self.changed)
        self.status("awaiting_decision")
        self.record("defer")
        self.status("deferred")
        self.record("resume")
        self.status("awaiting_decision")
        decision = self.record("request_changes", "Outside agreed scope")
        self.assertEqual(self.status("revision_requested")["decision"], decision["token"])

    def test_changed_and_unavailable_input(self):
        self.record("plan_scope_check", "1:1")
        self.record("keep_draft", "OK")
        self.status("decision_met")
        self.file.write_bytes(self.file.read_bytes() + b"// drift\n")
        self.assertEqual(self.status("blocked", 3)["health"], "stale")
        self.base.rename(self.tmp / "moved")
        self.assertEqual(self.status("blocked", 3)["health"], "unavailable")
        (self.job / "collected.json").write_text("{}")
        self.action("eligibility", code=2)

    def test_frozen_range_and_pure_read(self):
        last = len(self.original.splitlines())
        for value in ("", "1", "0:1", "2:1", "-1:2", "1:2:3", "01:2", "1: 2",
                      "1:3.0", "1:2\n", "1:99999999999999", f"1:{last+1}"):
            with self.subTest(value=value):
                self.action("preview-intervention", "plan_scope_check", value, code=2)
        self.record("plan_scope_check", f"{last}:{last}")
        snapshot = {p: p.stat().st_mtime_ns for p in self.store.rglob("*")}
        self.assertEqual(self.status("awaiting_decision"), self.status("awaiting_decision"))
        self.assertEqual(snapshot, {p: p.stat().st_mtime_ns for p in self.store.rglob("*")})
        (self.journal / "1.json").write_text("{}")
        self.action("eligibility", code=2)

    def test_race_and_retry(self):
        tokens = {value: self.preview("plan_scope_check", value)["token"] for value in ("1:2", "3:4")}

        def commit(value):
            return sp.run([dispatch.CLI, "work", "intervene", self.store, "draft",
                           "plan_scope_check", value, tokens[value]], env={}, timeout=8,
                          capture_output=True).returncode

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(commit, tokens)), [0, 2])
        winner = self.status("awaiting_decision")["lines"]
        self.assertEqual(commit(winner), 0)
        self.assertEqual(len(self.action("history")), 1)

    def test_terminal_plan_and_reopen(self):
        output = sp.check_output([dispatch.CLI, "workspace", self.store], env={}, timeout=8,
                                 input="1\n6\n1:2\nyes\n1\nUseful\nyes\nq\n", text=True)
        self.assertIn("Plan scope check", output)
        self.assertIn("Decision met; no prior permission | not run", output)
        reopened = sp.check_output([dispatch.CLI, "workspace", self.store], env={}, timeout=8,
                                   input="q\n", text=True)
        self.assertIn("Decision met; no prior permission", reopened)
        self.status("decision_met")

    def test_automatic_confirmation_without_eligibility_call(self):
        before = self.inventory()
        for kind, value, expected in [
                ("plan_scope_check", "1:1", "awaiting_decision"),
                ("defer", "", "deferred"), ("resume", "", "awaiting_decision"),
                ("keep_draft", "Retain locally", "decision_met")]:
            preview = self.preview(kind, value)
            result = self.action("intervene", kind, value, preview["token"])
            self.assertEqual(result["status"], "recorded")
            progress = result["followup"]
            self.assertEqual(progress["status"], expected)
            self.assertEqual(progress["history"], preview["token"])
            self.assertFalse(progress["authorized"] or progress["runnable"])
            self.assertEqual(self.browse()[0]["followup"], progress)
            self.assertEqual(self.detail()["situation"]["followup"], progress)
        self.assertEqual(before, self.inventory())
        self.assertEqual({p.name for p in self.journal.iterdir()},
                         {"1.json", "2.json", "3.json", "4.json"})

    def test_lost_reply_and_retry_after_new_information(self):
        plan = self.record("plan_scope_check", "1:2")
        decision = self.preview("keep_draft", "Retain locally")
        args = ["intervene", self.store, "draft", "keep_draft", "Retain locally", decision["token"]]
        sp.run([dispatch.CLI, "work", *args, "--json"], env={}, check=True,
               stdout=sp.DEVNULL, timeout=8)
        # Simulate publication before the staging link was removed.
        os.link(self.journal / "2.json", self.journal / ".satori-event.tmp")
        report = self.browse()[0]["followup"]
        self.assertEqual(report["plan"], plan["token"])
        self.assertEqual(report["decision"], decision["token"])
        self.assertEqual(report["status"], "decision_met")
        note = self.record("add_context", "New context after decision")
        retry = self.call(*args)
        self.assertEqual(retry["status"], "already_recorded")
        self.assertEqual(retry["receipt"], decision)
        self.assertEqual(retry["followup"], dict(report, history=note["token"]))
        self.file.write_bytes(self.file.read_bytes() + b"// Changed base\n")
        retry = self.call(*args)
        self.assertEqual(retry["followup"], self.status("blocked", 3))
        self.assertFalse(retry["followup"]["decision_eligible"])
        self.assertEqual(len(self.action("history")), 3)

    def test_bad_evidence_never_reuses_positive_result(self):
        self.record("plan_scope_check", "1:2")
        receipt = self.record("keep_draft", "OK")
        self.assertTrue(self.browse()[0]["followup"]["decision_eligible"])
        (self.job / "collected.json").write_text("{}")
        row, = self.browse()
        self.assertEqual(row["health"], "invalid")
        self.assertIsNone(row.get("followup"))
        reply = self.action("intervene", "keep_draft", "OK", receipt["token"], code=2)
        self.assertIn("recorded", reply["error"])
        self.assertNotIn("followup", reply)
        self.assertEqual(len(self.action("history")), 2)

    def test_concurrent_decisions_one_transition(self):
        self.record("plan_scope_check", "1:2")
        requests = [(kind, self.preview(kind, "Reason")["token"])
                    for kind in ("keep_draft", "request_changes")]

        def submit(pair):
            kind, token = pair
            p = sp.run([dispatch.CLI, "work", "intervene", self.store, "draft", kind,
                        "Reason", token, "--json"], env={}, timeout=8, capture_output=True)
            return p.returncode, json.loads(p.stdout)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(submit, requests), key=lambda pair: pair[0])
        self.assertEqual([rc for rc, _ in results], [0, 2])
        winner = results[0][1]
        self.assertEqual(winner["followup"]["decision"], winner["receipt"]["token"])
        self.assertEqual(winner["followup"], self.browse()[0]["followup"])
        self.assertEqual(len(self.action("history")), 2)


if __name__ == "__main__":
    unittest.main()
