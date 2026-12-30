"""Disposable process leases and owner-visible runtime refusal. No inference."""
import fcntl
import json
import os
import subprocess
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

import correction
import dispatch


class Activity(correction.Correction):
    def wait_controller(self, seconds="15"):
        cmd = [dispatch.CLI, "work", "controller", self.store, "draft",
               self.tmp / "missing", seconds, "--json"]
        worker = subprocess.Popen(cmd, cwd=self.tmp, env={}, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        def cleanup():
            if worker.poll() is None:
                worker.terminate()
            worker.communicate(timeout=5)
        self.addCleanup(cleanup)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if worker.poll() is not None:
                self.fail(worker.communicate())
            if self.row()["execution"]["controller"] == "waiting":
                return worker
            time.sleep(.05)
        self.fail("controller did not acquire a visible waiting lease")

    def test_waiting_to_stopped(self):
        self.ready()
        self.assertEqual(self.row()["execution"]["controller"], "stopped")
        worker = self.wait_controller()
        row = self.row()
        self.assertIsNone(row.get("progress"))
        self.assertEqual(row["execution"]["phase"], "awaiting_request")
        self.assertIn("Controller: waiting", self.session("1\nq\n"))
        self.assertIn("already claimed", self.run_once()["error"])
        worker.terminate()
        worker.communicate(timeout=5)
        self.assertEqual(self.row()["execution"]["controller"], "interrupted")
        self.assertEqual(self.run_once(0)["status"], "idle")
        self.assertEqual(self.row()["execution"]["controller"], "stopped")

    def test_visible_failure_after_owner_exits(self):
        self.ready()
        worker = self.wait_controller()
        self.session("1\n2\nNeeds to be clearer\nyes\nq\n")
        out, err = worker.communicate(timeout=10)
        self.assertEqual(worker.returncode, 2, (out, err))
        row = self.row()
        self.assertEqual(row["attention"], "answered")
        self.assertEqual(row["progress"]["status"], "revision_pending")
        self.assertEqual(row["progress"]["attempts_used"], 0)
        x = row["execution"]
        self.assertEqual(x["controller"], "stopped")
        self.assertEqual(x["issue"], "runtime_unverified")
        self.assertEqual(x["attention"], "intervention_required")
        self.assertEqual((x["attempt"], x["model"], x["remaining"]), (1, "qwen2.5-0.5b", 1))
        self.assertGreater(x["last_activity_unix"], 0)
        self.assertIn("Cannot verify qwen2.5-0.5b", self.session("b\n1\nq\n"))
        self.assertEqual(self.call("situation", self.store, "draft")["situation"], row)
        self.assertNotIn(str(self.tmp), (self.store / ".history/.activity-draft.json").read_text())

    def test_correction_blocker_is_separate(self):
        self.pending()
        row = self.row()
        x = row["execution"]
        self.assertEqual((x["model"], x["remaining"], x["attempt"]), ("qwen2.5-1.5b", 1, 2))
        self.assertEqual(x["issue"], "runtime_unverified")
        self.assertEqual(row["progress"]["status"], "correction_pending")
        self.assertIn("Cannot verify qwen2.5-1.5b", self.session("b\n1\nq\n"))
        self.assertIn("last activity:", self.session("b\n1\nq\n"))
        self.assertIn("both trusted runtimes", row["next"])
        self.policy("revoke", self.binding)
        row = self.row()
        self.assertEqual(row["execution"]["issue"], "revoked")
        self.assertEqual(row["execution"]["remaining"], 0)
        self.assertNotIn("Cannot verify", row["next"])
        self.assertFalse(self.second.exists())

    def test_no_false_liveness_with_concurrent_readers(self):
        self.request_pair()
        with ThreadPoolExecutor(2) as pool:
            rows = list(pool.map(lambda _: self.row(), range(8)))
        self.assertTrue(all(r["execution"]["controller"] == "stopped" for r in rows))
        self.assertTrue(all(r["execution"]["issue"] == "controller_absent" for r in rows))
        self.assertIn("No active controller", self.session("b\n1\nq\n"))
        self.assertFalse(self.root.exists())

    def test_stale_or_invalid_diagnostics_cannot_grant_work(self):
        self.pending()
        path = self.store / ".history/.activity-draft.json"
        original = json.loads(path.read_bytes())
        for changed in [dict(original, request="0"*64), dict(original, attempt=1),
                        dict(original, grant="0"*64), dict(original, event="forged"),
                        dict(original, unix=int(time.time()) + 3600), {}]:
            path.write_bytes(correction.encode(changed))
            row = self.row()
            self.assertEqual(row["execution"]["issue"], "controller_absent")
            self.assertEqual(row["progress"]["attempts_used"], 1)
        self.resume()
        self.assertEqual(self.row()["execution"]["issue"], "runtime_unverified")
        self.assertFalse(self.second.exists())

    def test_live_attempt_and_lost_lease(self):
        self.reserve()
        fd = os.open(self.second, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            x = self.row()["execution"]
            self.assertEqual((x["controller"], x["phase"], x["remaining"]), ("active", "correcting", 0))
            self.assertEqual(x["issue"], "")
        finally:
            os.close(fd)
        x = self.row()["execution"]
        self.assertEqual((x["controller"], x["issue"]), ("interrupted", "interrupted"))
        self.assertEqual(x["attention"], "intervention_required")

    def test_publication_supersedes_diagnostic(self):
        self.reserve()
        self.result(self.second, correction.PASS)
        self.resume(0)
        parent, child = self.call("situations", self.store)
        x = parent["execution"]
        self.assertEqual((x["phase"], x["issue"], x["remaining"]), ("published", "", 0))
        self.assertEqual(x["attention"], "none")
        self.assertEqual(child["attention"], "needs_review")
        self.assertIsNone(child.get("execution"))


if __name__ == "__main__":
    unittest.main()
