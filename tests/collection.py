"""Offline D1: simulate the exact saved turn boundary, never launch a worker."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import subprocess
import time
import unittest

import controller
import dispatch


def digest(data):
    return sha256(data).hexdigest()


class Collection(controller.Controller):
    def test_revocation_does_not_erase_publication(self):
        self.saved()
        self.run_once(0)
        self.policy("revoke", self.binding)
        parent, child = self.call("situations", self.store)
        self.assertEqual(parent["progress"]["status"], "published")
        self.assertEqual(child["attention"], "needs_review")
        self.run_once()

    def test_evaluation_drift(self):
        self.saved("This filter hides all reviews. Clear the filter to see all reviews.")
        self.run_once(3)
        path = self.dir / "evaluation.json"
        path.write_text(path.read_text().replace("missing_press_A", "invalid_format"))
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")
        self.run_once()

    def test_full_workspace(self):
        self.saved()
        entry = json.loads((self.store / "draft.json").read_text())
        for i in range(63):
            (self.store / f"other{i}.json").write_text(json.dumps(
                dict(entry, job=str(self.tmp / f"other{i}"), id=f"other{i}")))
        self.run_once(3)
        self.assertEqual(self.call("situation", self.store, "draft")["situation"]["progress"]["blocker"], "workspace_full")
        self.assertFalse((self.store / (self.child + ".json")).exists())

    def enable(self, *args, code=0):
        return self.call("arm-review", self.store, "draft", *args, code=code)

    def saved(self, answer="This filter hides all reviews. Press A to reveal all reviews.", legacy=False):
        self.binding = self.bind()
        arm = self.arm if legacy else self.enable
        self.key = arm()["token"]
        arm(self.key)
        request = self.request()
        if not legacy:
            self.assertIn("Automatically evaluate", request["action"]["effect"])
            self.assertEqual(request["action"]["version"], "owner-intervention-v4")
        self.confirm(request)
        self.token = request["token"]
        self.child = "rev-" + self.token
        self.dir = self.store / ".history" / (".turn-" + self.token)
        self.dir.mkdir(mode=0o700)
        claim = json.dumps(digest(f"controller-v1:{self.key}:{self.token}".encode())).encode()
        raw = json.dumps(answer + " [end of text]").encode()
        (self.dir / "claim.json").write_bytes(claim)
        (self.dir / "response.json").write_bytes(raw)
        result = dict(claim=digest(claim), state="response_ready",
                      finished=int(time.time()), response=digest(raw))
        (self.dir / "result.json").write_text(json.dumps(result, separators=(",", ":")))
        self.assertEqual(self.row()["progress"]["status"], "response_ready")

    def test_grants_do_not_upgrade(self):
        self.bind()
        old = self.arm()["token"]
        self.enable(old, code=2)
        self.enable(self.enable()["token"])
        self.arm(old, code=2)
        self.assertIn("Automatically evaluate", self.request()["action"]["effect"])

    def test_old_response_stays_manual(self):
        self.saved(legacy=True)
        self.enable(code=2)
        self.run_once()
        self.assertFalse((self.dir / "evaluation.json").exists())

    def test_publish(self):
        self.saved()
        history = self.history()
        out = self.run_once(0)
        self.assertEqual(out["state"], "published")
        self.assertEqual(out["review"], self.child)
        self.assertEqual(out["evaluation"]["verdict"], "reviewable")
        self.assertEqual(self.history(), history)
        parent, child = self.call("situations", self.store)
        self.assertEqual((parent["attention"], parent["progress"]["status"]), ("answered", "published"))
        self.assertEqual((child["id"], child["attention"]), (self.child, "needs_review"))
        self.assertEqual(self.call("revision-policy", self.store, self.child)["status"], "unbound")
        view = self.call("situation", self.store, self.child)["decision"]
        self.assertEqual(view["launch"], "local_controller")
        self.assertFalse(view["review"]["authorized"] or view["review"]["verified"])
        self.assertIn("reveal all reviews", view["change"]["after"])
        out = self.session("n\n1\nv\ne\n1\nClearer now\nyes\nq\n")
        self.assertIn("reveal all reviews", out)
        self.assertIn("Local controller", out)
        self.assertEqual(self.call("situation", self.store, self.child)["situation"]["attention"], "answered")
        self.run_once()
        self.assertEqual(self.target.read_text(), self.source)
        self.assertEqual(self.inventory(), self.before)

    def test_criteria_block(self):
        self.saved("This filter hides all reviews. Clear the filter to see all reviews.")
        out = self.run_once(3)
        self.assertEqual(out["evaluation"]["verdict"], "correctable")
        self.assertEqual(self.row()["progress"]["blocker"], "missing_press_A")
        self.assertIn("missing_press_A", self.session("b\n1\nq\n"))
        self.run_once()
        self.assertFalse((self.dir / "review").exists())

    def test_malformed(self):
        self.saved("hello!")
        self.assertEqual(self.run_once(3)["evaluation"]["verdict"], "blocked")
        self.assertEqual(self.row()["progress"]["blocker"], "invalid_format")

    def test_drift(self):
        self.saved()
        self.target.write_text(self.source + "// moved\n")
        self.run_once()
        self.assertEqual(self.row()["progress"]["blocker"], "source")
        self.assertFalse((self.dir / "evaluation.json").exists())

    def test_revoke(self):
        self.saved()
        self.policy("revoke", self.binding)
        self.run_once()
        self.assertEqual(self.row()["progress"]["blocker"], "revoked")
        self.assertFalse((self.dir / "evaluation.json").exists())

    def test_conflict(self):
        self.saved()
        (self.dir / "response.json").write_text('"different"')
        self.run_once()
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")

    def test_recover_and_race(self):
        self.saved()
        (self.dir / ".stage-0").mkdir()
        self.run_once(0)
        path = self.store / (self.child + ".json")
        expected = path.read_bytes()
        path.rename(self.dir / "registration.json")
        cmd = [dispatch.CLI, "work", "controller", self.store, "draft", self.tmp / "missing", "0", "--json"]
        with ThreadPoolExecutor(2) as pool:
            runs = list(pool.map(lambda _: subprocess.run(cmd, capture_output=True, timeout=10), range(2)))
        self.assertEqual(sorted(r.returncode for r in runs), [0, 2])
        self.assertEqual(path.read_bytes(), expected)
        self.assertEqual(len(self.call("situations", self.store)), 2)
        (self.dir / "review/inbox/proposal.json").write_text("{}")
        parent, child = self.call("situations", self.store)
        self.assertEqual(parent["progress"]["blocker"], "controller_evidence")
        self.assertEqual(child["health"], "invalid")


if __name__ == "__main__":
    unittest.main()
