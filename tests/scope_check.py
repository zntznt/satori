"""Offline single-attempt comparisons on disposable manual reviews only."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import subprocess as sp
import time
import unittest

import dispatch
import workspace
import work_order
import eligibility


class Scope(unittest.TestCase):
    call = eligibility.Eligibility.call
    prepare = eligibility.Eligibility.prepare
    collect = eligibility.Eligibility.collect
    assign = eligibility.Eligibility.assign
    register = eligibility.Eligibility.register
    detail = eligibility.Eligibility.detail
    browse = eligibility.Eligibility.browse
    action = eligibility.Eligibility.action
    preview = eligibility.Eligibility.preview
    record = eligibility.Eligibility.record

    def setUp(self):
        work_order.WorkOrder.setUp(self)
        self.store = self.tmp / "private workspace"
        self.store.mkdir(mode=0o700)
        self.attempt = self.store / ".history/.scope-draft"
        self.until = str(int(time.time()) + 600)

    def job_for(self, replacement="α\r\nnew\nmore\nend", original="α\r\nold\nend"):
        self.target.write_bytes(original.encode())
        self.assignment.write_text(json.dumps(self.assign(self.order)))
        self.changed.write_bytes(replacement.encode())
        self.response.write_text(json.dumps(self.call(
            "propose", self.assignment, self.changed, "author", "manual", "No test")))
        self.prepare()
        self.entry = workspace.Workspace.finish(self)

    def grant(self, deadline=None):
        self.record("plan_scope_check", "2:2")
        self.record("allow_scope_check", deadline or self.until)
        self.assertFalse(self.attempt.exists())

    def compare(self, expected):
        self.grant()
        self.record("keep_draft", "OK")
        r = self.action("eligibility")
        self.assertEqual((r["permission"], r["outcome"]), ("consumed", expected))
        self.assertEqual(self.browse()[0]["followup"], r)

    def test_expansion(self):
        self.job_for()
        self.compare("pass")
        self.assertEqual(self.target.read_bytes(), "α\r\nold\nend".encode())

    def test_deletion(self):
        self.job_for("α\r\nend")
        self.compare("pass")

    def test_joined_suffix(self):
        self.job_for("α\r\nnewend")
        self.compare("mismatch")
        self.assertEqual(self.action("eligibility")["evidence"]["reason"], "boundary")

    def test_prefix(self):
        self.job_for("α\nnew\nend")
        self.compare("mismatch")
        self.assertEqual(self.action("eligibility")["evidence"]["reason"], "prefix")

    def test_suffix(self):
        self.job_for("α\r\nnew\nend\n")
        self.compare("mismatch")
        self.assertEqual(self.action("eligibility")["evidence"]["reason"], "suffix")

    def test_overlap(self):
        self.job_for("same\n", "same\nold\nsame\n")
        self.compare("mismatch")
        self.assertEqual(self.action("eligibility")["evidence"]["reason"], "overlap")

    def test_revocation(self):
        self.job_for()
        self.grant()
        old = self.preview("keep_draft", "OK")["token"]
        self.record("defer")
        self.record("revoke_scope_check")
        self.record("resume")
        self.action("intervene", "keep_draft", "OK", old, code=2)
        self.record("keep_draft", "OK")
        self.assertEqual(self.action("eligibility")["permission"], "revoked")
        self.assertFalse(self.attempt.exists())

    def test_permission_boundaries(self):
        self.job_for()
        self.action("preview-intervention", "allow_scope_check", self.until, code=2)
        self.record("plan_scope_check", "2:2")
        for value in ["0", self.until + "0", "01", "1", "abc"]:
            self.action("preview-intervention", "allow_scope_check", value, code=2)
        self.record("keep_draft", "OK")
        self.action("preview-intervention", "allow_scope_check", self.until, code=2)
        self.assertFalse(self.attempt.exists())

    def test_expiry(self):
        self.job_for()
        deadline = int(time.time()) + 3
        self.grant(str(deadline))
        time.sleep(max(0, deadline - time.time() + .05))
        self.record("keep_draft", "OK")
        self.assertEqual(self.action("eligibility")["permission"], "expired")
        self.assertFalse(self.attempt.exists())

    def test_stale(self):
        self.job_for()
        self.grant()
        token = self.preview("keep_draft", "OK")["token"]
        self.target.write_bytes(b"drift")
        self.action("intervene", "keep_draft", "OK", token, code=2)
        self.assertFalse(self.attempt.exists())

    def test_revision(self):
        self.job_for()
        self.grant()
        self.record("request_changes", "Try again")
        self.assertFalse(self.attempt.exists())

    def test_race_and_interruption(self):
        self.job_for()
        self.grant()
        args = ("keep_draft", "OK")
        token = self.preview(*args)["token"]
        def confirm(_):
            return self.action("intervene", *args, token)
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(confirm, range(2)))
        self.assertCountEqual([r["status"] for r in results], ["recorded", "already_recorded"])
        self.assertTrue(all(r["followup"]["outcome"] == "pass" for r in results))
        result = self.attempt / "result.json"
        result.unlink()
        self.assertEqual(confirm(None)["followup"]["outcome"], "interrupted")
        self.assertEqual(self.action("eligibility")["evidence"]["phase"], "interrupted")
        self.record("add_context", "Read only")
        self.assertFalse(result.exists())
        result.write_text('"unrelated"')
        self.action("eligibility", code=2)

    def test_linked_evidence_and_restart(self):
        self.job_for()
        self.compare("pass")
        report = self.action("eligibility")
        evidence = report["evidence"]
        claim = (self.attempt / "claim.json").read_bytes()
        result = (self.attempt / "result.json").read_bytes()
        self.assertEqual(evidence["phase"], "completed")
        self.assertEqual(evidence["claim_sha256"], sha256(claim).hexdigest())
        self.assertEqual(evidence["result_sha256"], sha256(result).hexdigest())
        self.assertEqual(json.loads(claim), dict(
            version="scope-claim-v1", recipe=report["check"], review=report["revision"],
            plan=report["plan"], grant=report["grant"], decision=report["decision"],
            file=report["file"], lines="2:2",
            original_sha256=sha256(self.target.read_bytes()).hexdigest(),
            proposal_sha256=sha256((self.inbox / "proposal.json").read_bytes()).hexdigest()))
        self.assertEqual(json.loads(result), dict(version="scope-result-v1", outcome="pass",
                         reason="outside_preserved", claim_sha256=evidence["claim_sha256"],
                         checksum=sha256(("scope-result-v1:" + evidence["claim_sha256"] +
                                          ":outside_preserved").encode()).hexdigest()))
        self.record("add_context", "Remember this")
        self.target.write_bytes(b"drift")
        reopened = self.action("eligibility", code=3)
        self.assertEqual(reopened["evidence"], evidence)
        self.assertEqual(reopened["status"], "blocked")
        self.assertFalse(reopened["decision_eligible"])
        self.assertEqual((self.attempt / "result.json").read_bytes(), result)

    def test_unstarted_after_decision(self):
        self.job_for()
        self.grant()
        self.assertEqual(self.action("eligibility")["evidence"]["phase"], "not_started")
        receipt = self.record("keep_draft", "OK")
        # Recreate the durable state immediately before the first link.
        (self.attempt / "result.json").unlink()
        (self.attempt / "claim.json").rename(self.attempt / ".satori-event.tmp")
        retry = self.action("intervene", "keep_draft", "OK", receipt["token"])
        self.assertEqual(retry["followup"]["evidence"]["phase"], "not_started")
        self.assertEqual(retry["followup"]["permission"], "closed")
        self.assertFalse((self.attempt / "claim.json").exists())

    def test_invalid_evidence_is_local_to_review(self):
        self.job_for()
        self.compare("pass")
        claim = self.attempt / "claim.json"
        original = claim.read_bytes()
        result = self.attempt / "result.json"
        saved = result.read_bytes()
        for path, bad in [(claim, original.replace(b"2:2", b"1:2")),
                          (result, saved.replace(b"pass", b"mismatch")),
                          (result, saved + b" "), (claim, None)]:
            with self.subTest(path=path, bad=bad):
                if bad is None:
                    path.unlink()
                else:
                    path.write_bytes(bad)
                self.action("eligibility", code=2)
                row, = self.browse()
                self.assertEqual((row["health"], row["eligible"]), ("invalid", []))
                self.assertIn("Invalid scope evidence", row["next"])
                self.action("preview-intervention", "add_context", "note", code=2)
                self.assertEqual(len(self.action("history")), 3)
                claim.write_bytes(original)
                result.write_bytes(saved)

    def test_changed_mismatch_reason(self):
        self.job_for("different\nnew\nend")
        self.compare("mismatch")
        path = self.attempt / "result.json"
        saved = path.read_bytes()
        self.assertIn(b'"prefix"', saved)
        path.write_bytes(saved.replace(b'"prefix"', b'"suffix"'))
        self.action("eligibility", code=2)
        self.assertEqual(self.browse()[0]["health"], "invalid")

    def test_legacy_result(self):
        self.job_for()
        self.compare("pass")
        r = self.action("eligibility")
        key = sha256(":".join(r[k] for k in
                     ("check", "revision", "plan", "grant", "decision")).encode()).hexdigest()
        (self.attempt / "claim.json").write_text(json.dumps(key))
        result = self.attempt / "result.json"
        for outcome in ("pass", "mismatch"):
            saved = json.dumps(key + ":" + outcome)
            result.write_text(saved)
            report = self.action("eligibility")
            self.assertEqual(report["outcome"], outcome)
            self.assertEqual(report["evidence"]["reason"], "legacy")
            self.assertEqual(result.read_text(), saved)

    def test_evidence_in_terminal_and_cli(self):
        self.job_for("α\r\nnewend")
        self.compare("mismatch")
        for command, keys in [(["workspace", self.store], "1\ne\nq\n"),
                              (["work", "eligibility", self.store, "draft"], "")]:
            output = sp.check_output([dispatch.CLI, *command], env={}, timeout=10,
                                     input=keys, text=True)
            self.assertIn("Scope evidence: completed | mismatch", output)
            self.assertIn("no longer starts on a line boundary", output)
            self.assertIn("Claim SHA-256:", output)

    def test_menu(self):
        self.job_for()
        output = sp.check_output([dispatch.CLI, "workspace", self.store], env={}, timeout=10,
                                 input="1\n6\n2:2\nyes\n6\n5\nyes\n1\nUseful\nyes\nq\n", text=True)
        self.assertIn("Allow one scope check", output)
        self.assertIn("Comparison: pass", output)


if __name__ == "__main__":
    unittest.main()
