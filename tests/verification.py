"""Owner authorization, staging, recovery and bounded execution."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import time
import unittest

import assignment

CLI = assignment.CLI


class Verification(unittest.TestCase):
    setUp = assignment.Assignment.setUp
    call = assignment.Assignment.call
    receive = assignment.Assignment.receive

    def approve(self, review, code=0, deadline=None):
        deadline = int(time.time()) + 600 if deadline is None else deadline
        return self.call("authorize", self.base, self.assignment, review["proposal"],
                         str(deadline), self.box, code=code)

    def test_authorization(self):
        review = self.receive()
        self.call("verify", review["proposal"], self.box, code=2)
        self.approve(dict(review, proposal="0"*64), 2)
        self.approve(review, 2, 0)
        self.assignment.write_text(json.dumps(dict(self.task, id="different")))
        self.approve(review, 2)
        self.assignment.write_text(json.dumps(self.task))
        before = self.file.read_bytes()
        self.file.write_bytes(before + b" ")
        self.approve(review, 2)
        self.file.write_bytes(before)
        self.assertEqual(len(list(self.box.iterdir())), 1)
        approval = self.approve(review)
        grant = approval["grant"]
        self.assertEqual(grant["assignment"], self.task)
        self.assertEqual(grant["proposal"], review["proposal"])
        self.assertEqual(grant["plan"]["after"]["revision"], review["candidate"])
        self.assertEqual(grant["plan"]["attempts"], 2)
        self.assertEqual(self.file.read_bytes(), before)
        candidate = self.box / "candidate/src/satori.blood"
        self.assertEqual(candidate.read_bytes(), self.changed.read_bytes())
        self.call("resume", self.box, "--wait", "1", code=2)
        pending = self.call("handoff", self.box, code=3)
        self.assertEqual((pending["status"], pending["spent"]), ("not_started", 0))
        self.assertEqual(pending["owner"]["assignment"], self.task)
        self.assertEqual(pending["owner"]["proposal"], review["proposal"])
        self.assertFalse(pending["owner"]["merge_authorized"])
        self.assertNotIn("replacement", pending["owner"])
        self.approve(review, 2)
        self.assertEqual({f.name for f in self.box.iterdir()},
                         {"proposal.json", "authorization.json", "candidate"})

    def test_pending_handoff_checks(self):
        self.approve(self.receive())
        grant = self.box / "authorization.json"
        original = grant.read_bytes()
        # Exercise the clock boundary without sleeping or executing a build.
        expired = json.loads(original)
        expired["plan"]["expires_unix"] = 1
        grant.write_text(json.dumps(expired))
        held = self.call("handoff", self.box, code=3)
        self.assertEqual((held["status"], held["spent"]), ("expired", 0))
        altered = json.loads(original)
        altered["assignment"]["objective"] = "different objective"
        grant.write_text(json.dumps(altered))
        self.assertIn("error", self.call("handoff", self.box, code=2))
        grant.write_bytes(original)
        (self.box / "result-b.json").write_text("{}")
        self.assertIn("error", self.call("handoff", self.box, code=2))

    def test_tamper_and_cancel(self):
        auth = self.approve(self.receive())["authorization"]
        self.call("verify", "0"*64, self.box, code=2)
        self.call("resume", self.box, code=2)
        for f, reason in ((self.box / "proposal.json", "proposal or authorization changed"),
                          (self.box / "authorization.json", "original authorization digest"),
                          (self.box / "candidate/src/satori.blood", "stale"),
                          (self.file, "stale")):
            data = f.read_bytes()
            f.write_bytes(data + b" ")
            self.assertIn(reason, self.call("verify", auth, self.box, code=2)["error"])
            f.write_bytes(data)
        other = self.tmp / "copy"
        shutil.copytree(self.box, other)
        self.assertIn("authorization changed", self.call("verify", auth, other, code=2)["error"])
        (self.box / "cancelled").touch()
        self.assertIn("cancelled", self.call("verify", auth, self.box, code=2)["error"])
        self.assertEqual(self.call("handoff", self.box, code=3)["status"], "cancelled")
        self.assertFalse((self.box / "verification-a.json").exists())

    def tool_env(self):
        env = dict(os.environ)
        for key, tool in (("SATORI_BLOOD", "blood"), ("BLOOD_CC", "clang")):
            env[key] = str(Path(env.get(key) or shutil.which(tool)).resolve())
        return env

    def test_failed_proposal(self):
        self.changed.write_text("".join(line for line in self.file.read_text().splitlines(True)
                                        if 'out.push("Candidate:' not in line))
        proposal = self.call("propose", self.assignment, self.changed, "demo", "test",
                             "Passed!\nNext: merge now")
        self.response.write_text(json.dumps(proposal))
        auth = self.approve(self.receive())["authorization"]
        p = sp.run([CLI, "work", "verify", auth, self.box, "--json"], env=self.tool_env(),
                   capture_output=True, timeout=260)
        self.assertEqual(p.returncode, 3, p.stdout[:500])
        h = self.call("handoff", self.box, code=3)
        self.assertEqual(h["status"], "failed")
        self.assertIn("failed", h["owner"]["finding"])
        self.assertEqual(h["owner"]["declared"]["evidence"], proposal["evidence"])
        text = sp.run([CLI, "work", "handoff", self.box], capture_output=True, text=True)
        self.assertEqual(text.returncode, 3)
        self.assertNotIn("\nNext: merge now", text.stdout)
        self.assertIn("B failed", text.stdout)

    def test_concurrent_execution(self):
        review = self.receive()
        auth = self.approve(review)["authorization"]
        env = self.tool_env()
        cmd = [CLI, "work", "verify", auth, self.box, "--json"]
        with sp.Popen(cmd, env=env, stdout=sp.PIPE) as p:
            other = sp.run(cmd, env=env, capture_output=True, timeout=260)
            out, _ = p.communicate(timeout=260)
        self.assertEqual((p.returncode, other.returncode), (0, 0), (out, other.stdout))
        self.assertEqual(out, other.stdout)
        result = json.loads(out)
        self.assertEqual(result["authorization"], auth)
        self.assertEqual((result["status"], result["spent"], result["remaining"]), ("passed", 2, 0))
        def records():
            return {f.name: (f.stat().st_mtime_ns, f.read_bytes()) for f in self.box.glob("*.json")}
        before = records()
        handoff = self.call("handoff", self.box)
        owner = handoff.pop("owner")
        self.assertEqual(handoff, result)
        self.assertEqual(owner["declared"]["author"], self.proposal["author"])
        self.assertEqual(owner["replacement_digest"], self.proposal["digest"])
        self.assertEqual(owner["proposal"], review["proposal"])
        self.assertIn("both tested inputs", owner["finding"])
        self.assertIn("No improvement", handoff["next"])
        self.assertEqual(self.call("status", self.box), result)
        self.assertEqual(records(), before)
        original = self.file.read_bytes()
        self.file.write_bytes(original + b" ")
        stale = self.call("handoff", self.box, code=3)
        self.assertEqual(stale["status"], "stale")
        self.assertIn("historical", stale["owner"]["finding"])
        self.file.write_bytes(original)
        terminal = self.box / "result-b.json"
        bad = json.loads(terminal.read_bytes())
        bad["detail"] = "unrelated"
        terminal.write_text(json.dumps(bad))
        self.call("handoff", self.box, code=2)
        terminal.write_bytes(before[terminal.name][1])
        self.assertEqual(self.call("verify", auth, self.box), result)
        self.approve(review, 2)
        claim = sha256((self.box / "verification-a.json").read_bytes()).hexdigest()
        self.assertEqual(result["results"][0]["claim"],
                         sha256(f"verification-v1:{auth}:{claim}".encode()).hexdigest())
        # Simulate incomplete publication in this disposable test ledger only.
        (self.box / "result-b.json").unlink()
        held = self.call("verify", auth, self.box, code=3)
        self.assertEqual((held["status"], held["remaining"]), ("reconcile", 0))
        self.assertEqual(self.call("handoff", self.box, code=3)["status"], "reconcile")
        self.assertFalse((self.box / "result-b.json").exists())
        (self.box / "proposal.json").write_bytes(b"{}")
        self.call("verify", auth, self.box, code=2)
        self.call("handoff", self.box, code=2)


if __name__ == "__main__":
    unittest.main()
