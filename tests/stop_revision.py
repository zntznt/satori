"""Black-box owner cancellation. No runtime or inference required."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import json
import os
import subprocess
import unittest

import correction
import dispatch


@contextmanager
def lease(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


class Stop(correction.Correction):
    def preview_stop(self, code=0):
        return self.call("preview-intervention", self.store, "draft", "stop_revision", code=code)

    def stop(self, token, code=0):
        return self.call("intervene", self.store, "draft", "stop_revision", token, code=code)

    def cancel_revision(self):
        preview = self.preview_stop()
        self.assertFalse(preview["authorized"])
        self.assertEqual(preview["status"], "preview")
        receipt = preview["receipt"]
        self.assertEqual(receipt["action"]["kind"], "stop_revision")
        result = self.stop(receipt["token"])
        self.assertEqual(result["status"], "recorded")
        self.assertEqual(result["receipt"], receipt)
        return receipt

    def test_owner_menu_and_reopen(self):
        self.request_pair()
        history = self.history()
        row = self.row()
        i = row["eligible"].index("stop_revision") + 1
        menu = self.session(f"1\n{i}\nno\nq\n")
        self.assertIn("Preview: Stop revision", menu)
        self.assertIn("Attempts spent: 0/2", menu)
        self.assertIn("may finish", menu)
        self.assertEqual(self.row(), row)
        out = self.session(f"1\n{i}\nyes\nq\n")
        self.assertIn("Stop recorded", out)
        self.assertIn("Stopped.", out)
        self.assertIn("Stop revision | policy revoked", self.session("1\nh\nq\n"))
        self.assertEqual(self.history(), history)
        row = self.row()
        self.assertEqual(row["attention"], "answered")
        self.assertEqual(row["progress"]["status"], "stopped")
        self.assertNotIn("stop_revision", row["eligible"])
        self.assertEqual(row["execution"]["remaining"], 0)
        self.assertEqual(row["execution"]["attention"], "none")
        self.assertEqual(self.policy()["status"], "revoked")
        self.resume()
        self.assertFalse(self.root.exists())

    def test_source_drift_does_not_hide_a_stop(self):
        self.request_pair()
        receipt = self.cancel_revision()
        self.target.write_text(self.source + "// changed after stop\n")
        row = self.row()
        self.assertEqual(row["health"], "stale")
        self.assertEqual(row["progress"]["status"], "stopped")
        self.assertEqual(row["progress"]["stop"], receipt)
        self.target.write_text(self.source)
        self.resume()
        self.assertFalse(self.root.exists())

    def test_queued_without_controller(self):
        self.bind()
        self.confirm(self.request())
        self.cancel_revision()
        self.assertEqual(self.row()["progress"]["status"], "stopped")
        self.assertIsNone(self.row().get("execution"))
        self.arm(code=2)

    def test_wrong_confirmation_and_simultaneous_replay(self):
        self.request_pair()
        key = self.preview_stop()["receipt"]["token"]
        self.stop(self.binding, code=2)
        self.stop(self.key, code=2)
        self.call("intervene", self.store, "draft", "stop_revision", "unexpected", key, code=2)
        self.assertEqual(self.row()["progress"]["status"], "revision_pending")
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(self.stop, [key, key]))
        self.assertEqual(sorted(r["status"] for r in replies), ["already_recorded", "recorded"])
        self.assertEqual(replies[0]["receipt"], replies[1]["receipt"])
        self.assertEqual(self.policy("revoke", self.binding)["status"], "revoked")
        self.assertEqual(self.stop(key)["status"], "already_recorded")
        self.stop(self.token, code=2)
        self.assertFalse(self.root.exists())

    def test_controller_check_drains(self):
        self.request_pair()
        with lease(self.store / ".history/.arm-draft.json"):
            self.cancel_revision()
            row = self.row()
            self.assertEqual(row["progress"]["status"], "stop_requested")
            self.assertIn("Refresh", row["next"])
            self.assertEqual(row["execution"]["remaining"], 0)
        self.assertEqual(self.row()["progress"]["status"], "stopped")
        self.resume()
        self.assertFalse(self.root.exists())

    def test_spent_worker_drains_without_retry(self):
        self.reserve()
        with lease(self.second):
            self.assertEqual(self.row()["progress"]["status"], "running")
            receipt = self.cancel_revision()
            self.assertEqual(receipt["action"]["attempts_used"], 2)
            self.assertEqual(self.row()["progress"]["status"], "stop_requested")
            self.resume()
        row = self.row()
        self.assertEqual(row["progress"]["status"], "stopped")
        self.assertEqual(row["progress"]["attempts_used"], 2)
        self.assertEqual(row["progress"]["stop"], receipt)
        self.resume()
        self.assertFalse((self.second / "result.json").exists())

    def test_between_models(self):
        self.pending()
        receipt = self.cancel_revision()
        self.assertEqual(receipt["action"]["stage"], "correction_pending")
        self.assertEqual(receipt["action"]["attempts_used"], 1)
        self.assertEqual(self.row()["progress"]["status"], "stopped")
        self.assertEqual(self.row()["execution"]["issue"], "")
        self.resume()
        self.assertFalse(self.second.exists())

    def test_phase_changed_needs_new_preview(self):
        self.first()
        old = self.preview_stop()["receipt"]
        self.assertEqual(old["action"]["stage"], "response_ready")
        self.resume()
        self.stop(old["token"], code=2)
        self.assertEqual(self.row()["progress"]["status"], "correction_pending")
        self.cancel_revision()

    def test_saved_response_cannot_publish_after_stop(self):
        self.first(correction.PASS)
        raw = (self.root / "response.json").read_bytes()
        self.cancel_revision()
        self.resume()
        self.assertEqual(self.row()["progress"]["status"], "stopped")
        self.assertEqual((self.root / "response.json").read_bytes(), raw)
        self.assertFalse((self.root / "review").exists())

    def test_publication_wins(self):
        self.first(correction.PASS)
        key = self.preview_stop()["receipt"]["token"]
        self.resume(0)
        rows = self.call("situations", self.store)
        self.preview_stop(code=2)
        self.stop(key, code=2)
        self.assertNotIn("stop_revision", rows[0]["eligible"])
        self.assertEqual(rows[1]["attention"], "needs_review")
        self.assertEqual(self.call("situations", self.store), rows)
        self.assertEqual(self.policy()["status"], "published")

    def test_concurrent_publication_or_stop(self):
        self.first(correction.PASS)
        key = self.preview_stop()["receipt"]["token"]
        commands = [["controller", self.store, "draft", self.tmp / "small", "0", self.tmp / "large"],
                    ["intervene", self.store, "draft", "stop_revision", key]]
        def run(args):
            return subprocess.run([dispatch.CLI, "work", *args, "--json"],
                                  capture_output=True, timeout=12, cwd=self.tmp, env={}).returncode
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(run, commands))
        self.assertIn(codes, ([0, 2], [2, 0]))
        rows = self.call("situations", self.store)
        self.assertEqual(len(rows), 2 if codes[0] == 0 else 1)
        self.assertEqual(rows[0]["progress"]["status"], "published" if codes[0] == 0 else "stopped")
        self.resume()

    def test_damaged_marker_still_denies_launch(self):
        self.request_pair()
        receipt = self.cancel_revision()
        marker = self.store / ".history/.revoked-draft.json"
        self.assertEqual(json.loads(marker.read_bytes()), receipt)
        receipt["action"]["attempts_used"] = 1
        marker.write_bytes(correction.encode(receipt))
        self.resume()
        self.policy(code=2)
        self.assertEqual(self.row()["progress"]["status"], "blocked")
        self.assertFalse(self.root.exists())

    def test_no_retroactive_stop(self):
        self.preview_stop(code=2)
        self.bind()
        self.preview_stop(code=2)
        self.confirm(self.request())
        self.policy("revoke", self.policy()["receipt"]["token"])
        self.preview_stop(code=2)
        row = self.row()
        self.assertNotIn("stop_revision", row["eligible"])
        self.assertEqual(row["progress"]["blocker"], "revoked")


if __name__ == "__main__":
    unittest.main()
