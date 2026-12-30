"""Exercise the release and supervisor with an isolated substitute for codex-box.
No real home, login, native Codex, model, network, or production bypass flag.
"""
from hashlib import sha256
import json
import shutil
import subprocess as sp
import time
import unittest

import coding_guard
import connection

CLI = coding_guard.CLI


class Live(unittest.TestCase):
    call = coding_guard.Guard.call
    prepare = coding_guard.Guard.prepare
    plan = coding_guard.Guard.plan
    approve = coding_guard.Guard.approve

    def setUp(self):
        coding_guard.Guard.setUp(self)
        self.job = self.tmp / "live"
        self.job.mkdir(mode=0o700)
        self.file = self.base / "label.js"
        self.file.write_text("export const label = 'draft';\n")
        order = self.tmp / "order"
        order.write_text(json.dumps(dict(file="label.js", objective="Rename draft",
                                         constraints="Keep exports", acceptance="Use pending")))
        self.task = self.call("assign-coding", self.base, "label", order)
        self.assignment.write_text(json.dumps(self.task))
        self.prepare("native")
        self.args[0] = self.job
        self.flags[0] = "--live-once-no-extra-charges"
        self.path = self.job / "coding-consent.json"
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        self.launcher = scripts / "check-codex"
        (self.tmp / "satori").symlink_to(CLI)
        shutil.copy(CLI.parent / "scripts/check-codex", self.launcher)
        for name in ("scripts/codex-capacity", "bwrap"):
            f = self.tmp / name
            f.write_text("#!/bin/sh\nexit 0\n")
            f.chmod(0o700)
        self.env = dict(HOME=str(self.tmp), PATH=f"{self.tmp}:/usr/bin:/bin")
        self.wire = self.tmp / "wire"

    def fixture(self, mode="ok"):
        consent = self.approve()["consent"]
        self.cmd = [self.launcher, "--submit-contained", *self.cmd[1:]]
        self.assertEqual(self.cmd[-1], consent)
        setup = connection.replies("/work")
        if mode == "quota":
            setup[3]["rateLimits"]["primary"]["usedPercent"] = 97
        frames = connection.frames(connection.replies("/work") + setup[2:4])
        tags = dict(threadId="private-thread", turnId="t1")
        edit = dict(id="label", before="draft", after="pending", evidence="Not run")
        if mode == "invalid":
            edit["before"] = "missing"
        item = dict(type="agentMessage", text=json.dumps(edit), id="m")
        events = [dict(id=5, result=dict(turn=dict(id="t1", status="inProgress"))),
                  dict(method="item/completed", params=dict(tags, item=item)),
                  dict(method="turn/completed", params=dict(threadId="private-thread",
                                                            turn=dict(id="t1", status="completed")))]
        if mode == "ok":
            counts = dict(totalTokens=120, inputTokens=80, outputTokens=40,
                          reasoningOutputTokens=0, cachedInputTokens=0)
            events.insert(2, dict(method="thread/tokenUsage/updated",
                                  params=dict(tags, tokenUsage=dict(total=counts, last=counts))))
        peer = self.tmp / "scripts/codex-box"
        peer.write_text(f"""#!/usr/bin/python3 -I
import json, sys, time, os
assert sys.argv[1] == "--subscription"
print({frames!r}, end="", flush=True)
with open(os.environ["HOME"]+"/wire","w") as log:
    for line in sys.stdin:
        log.write(line)
        log.flush()
        if json.loads(line)["method"] == "turn/start":
            if {mode!r} == "stall": time.sleep(30)
            if {mode!r} == "lost": sys.exit(0)
            for event in {events!r}: print(json.dumps(event),flush=True)
if {mode!r} == "unclean": sys.exit(1)
""")
        peer.chmod(0o700)

    def run_job(self, code):
        r = sp.run(self.cmd, env=self.env, capture_output=True, timeout=12)
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertNotIn(b"export const", r.stdout+r.stderr)

    def status(self, code=3):
        result = self.call("dispatch-status", self.job, code=code)
        self.assertEqual(result["mode"], "live")
        self.assertFalse(result["retry"])
        return result

    def owner_session(self, lines):
        result = sp.run([CLI, "workspace", self.store], input=lines.encode(), timeout=10,
                        env={}, capture_output=True, check=True)
        return result.stdout.decode()

    def test_workspace(self):
        self.fixture()
        self.run_job(0)
        self.store = self.tmp / "owner-store"
        self.store.mkdir(mode=0o700)
        def snapshot():
            return {p: p.read_bytes() for p in self.job.rglob("*") if p.is_file()}
        before = snapshot()
        out = self.owner_session(f"l\n{self.job}\nr\nb\n+\ndraft\n{self.job}\nyes\n1\nv\ne\nq\n")
        for text in ("Draft returned", "Registered draft", "needs_review",
                     "Codex | fixture-model", "120 tokens reported", "billing unresolved",
                     "export const label = 'draft'", "export const label = 'pending'"):
            self.assertIn(text, out)
        self.assertNotIn("Plan scope check", out)
        self.call("preview-intervention", self.store, "draft", "plan_scope_check", "1:1", code=2)
        self.assertIn("Recorded. No worker contacted.", self.owner_session("1\n2\nMore specific please\nyes\nq\n"))
        again = self.owner_session("a\n1\nh\nq\n")
        self.assertIn("answered", again)
        self.assertIn("More specific please", again)
        self.assertEqual(before, snapshot())

    def test_workspace_evidence(self):
        self.fixture()
        self.run_job(0)
        self.store = self.tmp / "owner-store"
        self.store.mkdir(mode=0o700)
        self.call("register", self.store, "draft", self.job)
        args = [self.store, "draft", "keep_draft", "Clearer"]
        receipt = self.call("preview-intervention", *args)["receipt"]
        self.file.write_text("changed")
        self.call("intervene", *args, receipt["token"], code=2)
        self.assertEqual(self.call("situations", self.store)[0]["health"], "stale")
        self.file.write_text("export const label = 'draft';\n")
        for name in ("guard-end", "live-usage", "live-ready", "live-draft", "inbox/proposal",
                     "coding-consent", "guard-seal", "live-turn"):
            path = self.job / (name + ".json")
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            self.assertEqual(self.call("situations", self.store)[0]["health"], "invalid", name)
            self.call("intervene", *args, receipt["token"], code=2)
            path.write_bytes(original)
        self.call("intervene", *args, receipt["token"])
        self.assertEqual(self.call("situations", self.store)[0]["attention"], "answered")

    def test_success(self):
        self.fixture()
        self.run_job(0)
        self.assertEqual(self.status(0)["status"], "review")
        sent = self.wire.read_bytes().splitlines()
        self.assertEqual([json.loads(x)["method"] for x in sent].count("turn/start"), 1)
        seal = json.loads((self.job / "guard-seal.json").read_bytes())
        self.assertEqual(sha256(sent[-1]).hexdigest(), seal["request"])
        proposal = self.job / "inbox/proposal.json"
        self.assertEqual(json.loads(proposal.read_bytes())["replacement"], "export const label = 'pending';\n")
        self.assertIn("draft", self.file.read_text())
        self.assertTrue(self.status(0)["accounting_unresolved"])
        usage = json.loads((self.job / "live-usage.json").read_bytes())
        self.assertEqual((usage["meter"], usage["reported_tokens"]), ("reported", 120))
        old = self.file.read_bytes()
        self.file.write_text("stale")
        self.assertEqual(self.status()["status"], "stale")
        self.file.write_bytes(old)
        self.run_job(3)
        self.assertEqual(self.wire.read_bytes().splitlines(), sent)
        proposal.write_text("{}")
        self.assertEqual(self.status()["status"], "inspect")

    def test_wrong_grant(self):
        live = self.plan()
        self.flags[0] = coding_guard.FLAG
        self.call("approve-coding", *self.args, live["digest"], *self.flags, code=2)
        self.fixture()
        self.run_job(3)
        self.assertFalse(self.wire.exists())

    def test_stale(self):
        self.fixture()
        self.file.write_text("changed")
        self.run_job(3)
        self.assertFalse(self.wire.exists())

    def test_rehearsal_cannot_claim_live_grant(self):
        self.fixture()
        self.cmd[1] = "--contained"
        self.run_job(3)
        self.assertFalse(self.wire.exists())
        self.assertFalse((self.job / "coding-guard.json").exists())

    def test_lost(self):
        self.fixture("lost")
        self.run_job(3)
        self.assertTrue(self.status()["turn_spent"])
        self.run_job(3)
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_unclean(self):
        self.fixture("unclean")
        self.run_job(3)
        self.assertTrue(self.status()["turn_spent"])
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_quota(self):
        self.fixture("quota")
        self.run_job(3)
        self.assertFalse(self.status()["turn_spent"])

    def test_invalid(self):
        self.fixture("invalid")
        self.run_job(3)
        usage = json.loads((self.job / "live-usage.json").read_bytes())
        self.assertEqual(usage["meter"], "unknown")
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_cancel(self):
        self.fixture("stall")
        with sp.Popen(self.cmd, env=self.env, stdout=sp.DEVNULL, stderr=sp.DEVNULL) as p:
            try:
                for _ in range(200):
                    if self.wire.exists() and b"turn/start" in self.wire.read_bytes():
                        break
                    time.sleep(.025)
                self.assertIn(b"turn/start", self.wire.read_bytes())
                self.store = self.tmp / "monitor"
                self.store.mkdir(mode=0o700)
                self.assertIn("waiting for a result", self.owner_session(f"l\n{self.job}\nq\n"))
                self.call("register", self.store, "draft", self.job, code=2)
                self.call("cancel", self.job, code=3)
                self.assertEqual(p.wait(timeout=6), 3)
            finally:
                if p.poll() is None:
                    p.terminate()
        self.assertEqual(self.status()["status"], "cancelled")
        self.assertFalse(list((self.job / "inbox").iterdir()))


if __name__ == "__main__":
    unittest.main()
