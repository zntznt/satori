"""Opt-in Codeboy integration test: runs two real sandboxed builds; no provider.
Run directly, outside the heavy lock. The watcher acquires it itself.
"""
import json
import subprocess as sp
import unittest

import auto_verify


class NativeQueue(unittest.TestCase):
    def test_competing_watchers_record_one_regression(self):
        fixture = auto_verify.Queue()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        store = fixture.store
        cli = auto_verify.ROOT / "scripts/auto-verify"

        def work(command):
            return json.loads(sp.check_output([auto_verify.ROOT / "satori", "work",
                                               command, store, "label", "--json"]))

        # Only queue this known, deliberately broken single-word edit.
        change = work("situation")["decision"]["change"]
        self.assertFalse(change["truncated"])
        self.assertEqual(change["before"].count("Showing"), 1)
        self.assertEqual(change["after"], change["before"].replace("Showing", "Displaying"))
        wire = fixture.peer.wire.read_bytes()
        with sp.Popen([cli, "watch", store, "15"]) as first:
            out = sp.check_output([cli, "queue", store, "label"], input="verify label\n",
                                  text=True, timeout=25)
            pin = out.split(" | plan ")[1].split()[0]
            print("Private run:", json.loads((store.parent / (store.name + ".verify-queue") /
                                              (pin + ".json")).read_bytes())["dir"], flush=True)
            second = sp.run([cli, "watch", store, "0"])
            codes = sorted([first.wait(), second.returncode])
        self.assertEqual(codes, [0, 1])  # one idle, one recorded regression
        status = sp.check_output([cli, "status", store, pin], text=True)
        self.assertIn("finish_marker", status)
        self.assertIn("candidate_failed", status)
        self.assertIn("No queued", sp.check_output([cli, "watch", store, "0"], text=True))
        record, = work("verification-evidence")
        self.assertEqual(record["plan"], pin)
        self.assertEqual(record["before"]["terminal"], "passed")
        self.assertEqual(record["after"]["terminal"], "failed")
        for side in ("before", "after"):
            for key in ("build", "manual", "hosted"):
                self.assertEqual(record[side][key], "passed")
        self.assertEqual(work("history"), [])
        self.assertEqual(fixture.peer.wire.read_bytes(), wire)
        report = sp.check_output([auto_verify.ROOT / "satori", "work", "briefing", store], text=True)
        self.assertIn("Terminal: passed -> failed", report)
        self.assertIn("candidate_failed", report)

        # Simulate interruption after publication, in this disposable queue only.
        (store.parent / (store.name + ".verify-queue") / (pin + ".finished")).rmdir()
        status = sp.check_output([cli, "status", store, pin], text=True)
        self.assertIn("claimed_check_evidence", status)
        self.assertIn("candidate_failed", status)
        self.assertIn("Watcher completion unconfirmed", status)
        self.assertEqual(fixture.status()[0]["status"], "candidate_failed")
        report = sp.check_output([auto_verify.ROOT / "satori", "work", "briefing", store], text=True)
        self.assertIn("Watcher completion unconfirmed", report)
        self.assertIn("No queued", sp.check_output([cli, "watch", store, "0"], text=True))
        self.assertEqual(work("verification-evidence"), [record])
        self.assertEqual(work("history"), [])
        self.assertEqual(fixture.peer.wire.read_bytes(), wire)


if __name__ == "__main__":
    unittest.main()
