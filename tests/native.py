"""One native fixture launch per job. No model, compiler or network."""
from hashlib import sha256
import json
import subprocess as sp
import time
import unittest

import dispatch

CLI = dispatch.CLI


class Native(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare
    collect = dispatch.Dispatch.collect
    status = dispatch.Dispatch.status

    def setUp(self):
        dispatch.Dispatch.setUp(self)
        self.file.write_text("".join(line for line in self.file.read_text().splitlines(True)
                                     if 'out.push("Candidate:' not in line))
        self.task = self.call("assign", self.base, "local-1")
        self.assignment.write_text(json.dumps(self.task))
        self.claim = self.job / "launch.json"
        self.end = self.job / "completion.json"

    def launch(self, adapter="fixture-v1", code=0):
        return self.call("dispatch", self.job, adapter, code=code)

    def active(self):
        self.prepare("native")
        proc = sp.Popen([CLI, "work", "dispatch", self.job, "fixture-slow", "--json"],
                        stdout=sp.PIPE, text=True)
        self.addCleanup(proc.communicate, timeout=8)
        for _ in range(150):
            if self.claim.exists():
                break
            time.sleep(0.01)
        self.assertTrue(self.claim.exists())
        self.assertEqual(self.status()["status"], "running")
        self.assertIsNone(proc.poll())
        return proc

    def test_success_and_recovery(self):
        self.prepare("native")
        self.assertEqual(self.status()["status"], "prepared")
        result = self.launch()
        self.assertEqual(result["launch"], "fixture_completed")
        self.assertFalse(result["review"]["authorized"])
        self.assertEqual(result["review"]["author"], "fixture-worker")
        self.assertEqual([p.name for p in self.inbox.iterdir()], ["proposal.json"])
        self.assertIn('out.push("Candidate: ${r.snapshot.files.candidate}', json.loads(self.drop.read_bytes())["replacement"])
        claim = json.loads(self.claim.read_bytes())
        end = json.loads(self.end.read_bytes())
        self.assertEqual(claim["binary"], sha256(CLI.read_bytes()).hexdigest())
        self.assertEqual(end["claim"], sha256(self.claim.read_bytes()).hexdigest())
        self.assertEqual(end["output"], sha256(self.drop.read_bytes()).hexdigest())
        stamps = {f: f.stat().st_mtime_ns for f in (self.claim, self.end, self.drop)}
        self.assertEqual(self.launch(), result)
        self.assertEqual(self.status(0), result)
        self.launch("fixture-empty", 2)
        # Simulate supervisor death after completion, before admission.
        (self.job / "collected.json").unlink()
        (self.job / "admitted.json").unlink()
        (self.inbox / "proposal.json").unlink()
        self.assertEqual(self.collect(), result)
        for f, stamp in stamps.items():
            self.assertEqual(f.stat().st_mtime_ns, stamp)
        self.end.write_text(json.dumps(dict(end, claim="0"*64)))
        self.collect(2)

    def test_race(self):
        p = self.active()
        before = self.claim.stat().st_ino
        self.assertEqual(self.launch("fixture-slow", 3)["status"], "running")
        out, _ = p.communicate(timeout=8)
        self.assertEqual(p.returncode, 0, out[:250])
        self.assertEqual(self.claim.stat().st_ino, before)
        self.assertEqual(json.loads(out), self.status(0))

    def test_cancel(self):
        p = self.active()
        self.assertEqual(self.call("cancel", self.job, code=3)["status"], "cancelling")
        out, _ = p.communicate(timeout=8)
        self.assertEqual(json.loads(out)["status"], "cancelled")
        self.assertEqual(self.launch("fixture-slow", 3)["status"], "cancelled")
        self.assertFalse(self.drop.exists())

    def test_supervisor_death(self):
        p = self.active()
        p.kill()
        p.communicate(timeout=6)
        self.drop.write_bytes(self.response.read_bytes())
        self.assertEqual(self.collect(3)["status"], "reconcile")
        self.assertEqual(self.launch("fixture-slow", 3)["status"], "reconcile")
        self.assertFalse(self.end.exists())
        self.assertFalse(list(self.inbox.iterdir()))

    def test_terminal_outcomes(self):
        for adapter, state in (("fixture-fail", "failed"), ("fixture-empty", "no_return"),
                               ("fixture-timeout", "timeout")):
            with self.subTest(adapter=adapter):
                self.job = self.tmp / adapter
                self.job.mkdir(mode=0o700)
                self.prepare("native")
                outcome = self.launch(adapter, 3)
                self.assertEqual(outcome["status"], state)
                self.assertEqual(self.collect(3), outcome)
                self.assertEqual(outcome["remaining"], 0)
                self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_preflight(self):
        self.prepare("native")
        self.launch("/bin/false", 2)
        self.assertFalse(self.claim.exists())
        self.assertEqual(self.call("cancel", self.job, code=3)["status"], "cancelled")
        self.assertEqual(self.launch(code=3)["status"], "cancelled")
        self.assertFalse(self.claim.exists())

    def test_manual_never_launches(self):
        self.prepare()
        self.launch(code=2)
        self.assertFalse(self.claim.exists())

    def test_late_completion(self):
        self.deadline = int(time.time()) + 2
        self.prepare("native")
        time.sleep(max(0, self.deadline - time.time() - 1))
        result = self.launch("fixture-slow", 3)
        self.assertEqual(result["status"], "expired")
        self.assertFalse(self.drop.exists())
        self.assertFalse(list(self.inbox.iterdir()))

    def test_injected_return_during_launch(self):
        p = self.active()
        self.drop.write_bytes(self.response.read_bytes())
        out, _ = p.communicate(timeout=8)
        self.assertEqual(json.loads(out)["status"], "conflict")
        self.assertEqual(self.collect(3)["status"], "conflict")
        self.assertFalse(list(self.inbox.iterdir()))

    def test_conflicting_return(self):
        self.prepare("native")
        self.launch()
        self.drop.write_bytes(self.response.read_bytes())
        self.collect(2)
        self.assertFalse((self.inbox / "authorization.json").exists())


if __name__ == "__main__":
    unittest.main()
