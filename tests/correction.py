"""Offline v5 consent, conditional handoff and restart tests. No native worker."""
import fcntl
import json
import os
import time
import unittest

import controller
from collection import digest

MISS = "This filter hides all reviews. Clear the filter to see all reviews."
PASS = "This filter hides all reviews. Press A to reveal all reviews."


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode()


class Correction(controller.Controller):
    def test_revoke_after_second_response(self):
        self.reserve()
        self.result(self.second, PASS)
        self.policy("revoke", self.binding)
        self.resume()
        self.assertEqual(self.row()["progress"]["blocker"], "revoked")
        self.assertFalse((self.root / "review").exists())

    def test_failed_process_is_not_a_miss(self):
        self.request_pair()
        self.root.mkdir(mode=0o700)
        claim = encode(digest(f"controller-v1:{self.key}:{self.token}".encode()))
        (self.root / "claim.json").write_bytes(claim)
        (self.root / "result.json").write_bytes(encode(dict(
            claim=digest(claim), state="failed", finished=int(time.time()), response="")))
        self.resume()
        self.assertEqual(self.row()["progress"]["blocker"], "failed")
        self.assertFalse(self.second.exists())

    def test_confirm_requires_fresh_preview(self):
        self.bind()
        preview = self.request()
        self.grant(self.grant()["token"])
        self.confirm(preview, code=2)
        out = self.session("1\n2\nBe clearer\nyes\nq\n")
        self.assertIn("up to two local turns", out)
        self.assertIn("one conditional correction", out)
        self.assertEqual(self.history()[-1]["action"]["version"], "owner-intervention-v5")

    def grant(self, *args, code=0):
        return self.call("arm-correction", self.store, "draft", *args, code=code)

    def resume(self, code=2):
        return self.call("controller", self.store, "draft", self.tmp / "small",
                         "0", self.tmp / "large", code=code)

    def request_pair(self):
        self.binding = self.bind()
        preview = self.grant()
        self.key = preview["token"]
        self.assertIn("up to two", preview["effect"])
        self.assertEqual(self.grant(self.key)["status"], "armed")
        r = self.request()
        self.assertEqual(r["action"]["version"], "owner-intervention-v5")
        self.assertEqual(r["action"]["effect"], preview["effect"])
        self.confirm(r)
        self.token = r["token"]
        self.root = self.store / ".history" / (".turn-" + self.token)
        self.second = self.root / "correction"
        self.assertEqual(self.row()["progress"]["attempts_limit"], 2)

    def result(self, path, answer):
        claim = digest((path / "claim.json").read_bytes())
        raw = encode(answer + " [end of text]")
        (path / "response.json").write_bytes(raw)
        (path / "result.json").write_bytes(encode(dict(
            claim=claim, state="response_ready", finished=int(time.time()), response=digest(raw))))
        self.assertEqual(self.row()["progress"]["status"], "response_ready")

    def first(self, answer=MISS):
        self.request_pair()
        self.root.mkdir(mode=0o700)
        key = digest(f"controller-v1:{self.key}:{self.token}".encode())
        (self.root / "claim.json").write_bytes(encode(key))
        self.result(self.root, answer)

    def pending(self):
        self.first()
        self.assertIn("unverified", self.resume()["error"])
        self.assertFalse(self.second.exists())
        p = self.row()["progress"]
        self.assertEqual((p["status"], p["attempts_used"]), ("correction_pending", 1))
        self.assertIn("Press A", p["next"])

    def reserve(self):
        self.pending()
        self.second.mkdir(mode=0o700)
        claim = dict(request=self.token, first_claim=digest((self.root / "claim.json").read_bytes()),
                     evaluation=digest((self.root / "evaluation.json").read_bytes()),
                     model="qwen2.5-1.5b", previous=MISS,
                     feedback="Start the second sentence with Press A to.")
        (self.second / "claim.json").write_bytes(encode(claim))

    def test_single_slot_ineligible(self):
        self.file.write_text(json.dumps(dict(self.spec, attempts=["qwen2.5-1.5b"])))
        self.bind()
        self.assertIn("two-model", self.grant(code=2)["error"])

    def test_no_upgrade_or_overlapping_paths(self):
        self.bind()
        old = self.request()
        other = self.call("arm-review", self.store, "draft")["token"]
        self.grant(other, code=2)
        self.grant(self.grant()["token"])
        self.confirm(old, code=2)
        self.confirm(self.request())
        self.run_once()
        self.call("controller", self.store, "draft", self.tmp / "same",
                  "0", self.tmp / "same", code=2)
        self.assertEqual(self.row()["progress"]["attempts_used"], 0)

    def test_first_pass(self):
        self.first(PASS)
        self.assertEqual(self.resume(0)["state"], "published")
        self.assertFalse(self.second.exists())
        self.resume()
        parent, child = self.call("situations", self.store)
        self.assertEqual(parent["progress"]["attempts_used"], 1)
        self.assertEqual(child["attention"], "needs_review")

    def test_malformed_stops(self):
        self.first("Try <a different key>.")
        self.assertEqual(self.resume(3)["evaluation"]["verdict"], "blocked")
        self.assertFalse(self.second.exists())
        self.resume()

    def test_revoke_before_correction(self):
        self.pending()
        self.policy("revoke", self.binding)
        self.resume()
        self.assertEqual(self.row()["progress"]["blocker"], "revoked")
        self.assertFalse(self.second.exists())

    def test_stale(self):
        self.pending()
        self.target.write_text(self.source + "// moved\n")
        self.resume()
        self.assertEqual(self.row()["progress"]["blocker"], "source")
        self.assertFalse(self.second.exists())

    def test_wrong_verdict(self):
        self.pending()
        path = self.root / "evaluation.json"
        path.write_text(path.read_text().replace("correctable", "blocked"))
        self.resume()
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")
        self.assertFalse(self.second.exists())

    def test_running_interruption_no_third(self):
        self.reserve()
        fd = os.open(self.second, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            p = self.row()["progress"]
            self.assertEqual((p["status"], p["attempts_used"]), ("running", 2))
            self.resume()
        finally:
            os.close(fd)
        self.assertEqual(self.row()["progress"]["blocker"], "interrupted")
        self.resume()

    def test_claim_bound_to_feedback(self):
        self.reserve()
        path = self.second / "claim.json"
        path.write_text(path.read_text().replace("Press A", "Press B"))
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")
        self.resume()

    def test_exhaustion(self):
        self.reserve()
        self.result(self.second, "This filter hides all reviews. Press A to quit.")
        self.assertEqual(self.resume(3)["evaluation"]["reason"], "missing_restore_action")
        p = self.row()["progress"]
        self.assertEqual((p["status"], p["attempts_used"]), ("blocked", 2))
        self.assertIn("Correction exhausted", p["next"])
        self.resume()
        self.assertFalse((self.root / "review").exists())

    def test_recover_second_then_publish_once(self):
        self.reserve()
        self.result(self.second, PASS)
        self.assertEqual(self.resume(0)["state"], "published")
        self.resume()
        self.policy("revoke", self.binding)
        parent, child = self.call("situations", self.store)
        p = parent["progress"]
        self.assertEqual((p["status"], p["attempts_used"]), ("published", 2))
        self.assertEqual(child["attention"], "needs_review")
        view = self.call("situation", self.store, child["id"])["decision"]
        self.assertIn(PASS, view["change"]["after"])
        self.assertIn("attempt 2", view["unverified_evidence"])
        self.assertFalse(view["review"]["authorized"])
        self.assertEqual(self.target.read_text(), self.source)
        (self.root / "response.json").write_bytes(encode("changed"))
        parent, child = self.call("situations", self.store)
        self.assertEqual(child["health"], "invalid")
        self.assertEqual(parent["progress"]["blocker"], "controller_evidence")


if __name__ == "__main__":
    unittest.main()
