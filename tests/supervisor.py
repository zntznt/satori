"""Drive only the Blood binary. All server messages are offline fixtures."""
import json
import os
from pathlib import Path
import select
import subprocess as sp
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"
WORK = ROOT / "examples/export"
MODEL = "gpt-6.3-astra"


class Supervisor(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.now = int(time.time())
        self.brief = json.loads(sp.check_output([CLI, "preview"], cwd=WORK))
        self.permit = dict(request="test", model=MODEL, expires=self.now+120,
                           packet=self.brief["packet"], automatic_reload_off=True)
        self.save()
        self.cmd = [CLI, "supervise", self.dir, "/isolated"]
        self.env = dict(os.environ, FLEET_PROVIDER="codex", FLEET_UNATTENDED="1")

    def save(self):
        (self.dir / "permit.json").write_text(json.dumps(self.permit))

    def admin(self, *args, code=0):
        verb, *tail = args or ("turn-status",)
        p = sp.run([CLI, verb, self.dir, *tail], capture_output=True, timeout=4)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout)
        return json.loads(p.stdout)

    def exercise(self, *, auth=None, isolation=None, quota=None, drop=False,
                 cancel=False, usage=True, unsupported=False, expected=0):
        with sp.Popen(self.cmd, cwd=WORK, env=self.env, stdin=sp.PIPE, stdout=sp.PIPE,
                      stderr=sp.PIPE, bufsize=0) as p:
            def send(**frame):
                p.stdin.write(json.dumps(frame).encode()+b"\n")

            def read(method):
                if not select.select([p.stdout], [], [], 3)[0]:
                    p.kill()
                    self.fail("timeout awaiting " + method)
                msg = json.loads(p.stdout.readline())
                self.assertEqual(msg["method"], method)
                return msg.get("params", {})

            def end():
                out, err = p.communicate(timeout=4)
                self.assertEqual(p.returncode, expected, (out, err))
                self.assertEqual(out, b"")
            try:
                read("initialize")
                send(id=1, result=dict(userAgent="test"))
                read("initialized")
                init = read("thread/start")
                self.assertEqual(init["environments"], [])
                self.assertEqual(init["dynamicTools"], [])
                self.assertTrue(init["isolatedDynamicTools"])
                t = dict(thread=dict(id="t", ephemeral=True), isolatedDynamicTools=True,
                         sandbox=dict(type="readOnly", networkAccess=False), cwd="/isolated",
                         model=MODEL, modelProvider="openai", serviceTier=None,
                         approvalPolicy="never", instructionSources=[])
                t.update(isolation or {})
                send(id=2, result=t)
                if isolation:
                    return end()
                read("account/read")
                send(id=3, result=dict(account=auth or dict(type="chatgpt", planType="prolite")))
                if auth:
                    return end()
                read("account/rateLimits/read")
                w = dict(usedPercent=18, windowDurationMins=10080, resetsAt=self.now+600)
                limits = dict(primary=w, secondary=None, limitId="codex", planType="prolite",
                              credits=dict(hasCredits=False, unlimited=False), spendControlReached=False,
                              rateLimitReachedType=None, individualLimit=None)
                limits.update(quota or {})
                if cancel:
                    (self.dir / "cancelled").touch()
                send(id=4, result=dict(rateLimitsByLimitId=dict(codex=limits)))
                if quota or cancel:
                    return end()
                turn = read("turn/start")
                self.assertTrue((self.dir / "dispatch.json").exists())
                self.assertEqual(json.loads(turn["input"][0]["text"]), self.brief)
                if drop:
                    return end()
                send(id=5, result=dict(turn=dict(id="turn1")))
                answer = dict(packet=self.brief["packet"], claim="moved", column="id",
                              before=1, after=2)
                if unsupported:
                    answer["decision"] = "accept"
                tags = dict(threadId="t", turnId="turn1")
                item = dict(type="agentMessage", text=json.dumps(answer))
                send(method="item/completed", params=dict(tags, item=item))
                if usage:
                    send(method="thread/tokenUsage/updated",
                         params=dict(tags, tokenUsage=dict(total=dict(totalTokens=93))))
                send(method="turn/completed", params=dict(threadId="t",
                     turn=dict(id="turn1", status="completed")))
                end()
            finally:
                if p.poll() is None:
                    p.kill()

    def test_meter_and_external_review(self):
        self.exercise()
        r = self.admin()
        self.assertEqual(r["status"], "reconcile")
        self.assertEqual(r["meter"]["total_tokens"], 93)
        self.assertEqual(r["meter"]["supported"]["column"], "id")
        self.admin("settle", r["dispatch"], "included", code=2)
        proof = self.dir / "provider-evidence"
        proof.write_text("Independent operator evidence for this fake transaction")
        self.admin("settle", r["dispatch"], "not-sent", code=2)
        self.admin("settle", "wrong", "included", code=2)
        for _ in range(2):
            self.assertEqual(self.admin("settle", r["dispatch"], "included")["remaining"], 0)
        proof.write_text("changed")
        self.admin(code=2)

    def test_unknown_consumption_no_replay(self):
        self.exercise(drop=True, expected=3)
        r = self.admin()
        self.assertEqual(r["status"], "reconcile")
        self.assertIsNone(r["meter"])
        again = sp.run(self.cmd, env=self.env, cwd=WORK, capture_output=True, timeout=3)
        self.assertEqual((again.returncode, again.stdout), (3, b""))

    def test_missing_meter(self):
        self.exercise(usage=False, expected=3)
        self.assertEqual(self.admin()["status"], "reconcile")

    def test_unsupported_still_metered(self):
        self.exercise(unsupported=True)
        self.assertIsNone(self.admin()["meter"]["supported"])

    def test_server_refusals(self):
        for patch in [dict(isolatedDynamicTools=False), dict(instructionSources=["x"]),
                      dict(cwd="/different"), dict(model="other"), dict(serviceTier="fast"),
                      dict(sandbox=dict(type="readOnly", networkAccess=True))]:
            self.exercise(isolation=patch, expected=2)
        self.exercise(auth=dict(type="apiKey"), expected=2)
        for patch in [dict(credits=None), dict(credits=dict(hasCredits=True, unlimited=False)),
                      dict(spendControlReached=True), dict(primary=None),
                      dict(secondary=dict(usedPercent=75, resetsAt=self.now+200, windowDurationMins=300))]:
            self.exercise(quota=patch, expected=2)
        self.exercise(cancel=True, expected=2)
        self.assertEqual(self.admin()["status"], "not dispatched")

    def test_local_refusals(self):
        original = self.permit
        for patch in [dict(expires=0), dict(packet="a"*64), dict(automatic_reload_off=False),
                      dict(model="another")]:
            self.permit = dict(original, **patch)
            self.save()
            p = sp.run(self.cmd, cwd=WORK, env=self.env, capture_output=True, timeout=3)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        self.assertEqual(self.admin()["status"], "not dispatched")


if __name__ == "__main__":
    unittest.main()
