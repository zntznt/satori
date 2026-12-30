"""Drive only the Blood binary. All server messages are offline fixtures."""
from copy import deepcopy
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
OMITTED = object()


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
                 cancel=False, usage=True, unsupported=False, expected=0,
                 permission=True, route=False, used=18, edit_limits=None, sequence=None):
        cmd = [CLI, "check-route", MODEL, "/isolated"] if route else self.cmd
        with sp.Popen(cmd, cwd=WORK, env=self.env, stdin=sp.PIPE, stdout=sp.PIPE,
                      stderr=sp.PIPE, bufsize=0) as p:
            def send(**frame):
                p.stdin.write(json.dumps(frame).encode()+b"\n")

            def read(method, *, allow_eof=False):
                if not select.select([p.stdout], [], [], 3)[0]:
                    p.kill()
                    self.fail("timeout awaiting " + method)
                line = p.stdout.readline()
                if not line and allow_eof:
                    return None
                msg = json.loads(line)
                self.assertEqual(msg["method"], method)
                return msg.get("params", {})

            def end(payload=None):
                out, err = p.communicate(input=payload, timeout=4)
                self.assertEqual(p.returncode, expected, (out, err))
                self.diagnostic = err
                self.assertEqual(out, b"")
            try:
                read("initialize")
                send(id=1, result=dict(userAgent="test", codexHome="/empty",
                                       platformFamily="unix", platformOs="linux"))
                read("initialized")
                init = read("thread/start")
                self.assertEqual(init["environments"], [])
                self.assertEqual(init["dynamicTools"], [])
                self.assertTrue(init["isolatedDynamicTools"])
                thread = dict(id="t", ephemeral=True, cliVersion="0.180.0", createdAt=self.now,
                              updatedAt=self.now, cwd="/isolated", modelProvider="openai",
                              preview="", projectId=None, sessionId="session", source="appServer",
                              status=dict(type="idle"), turns=[])
                t = dict(thread=thread, isolatedDynamicTools=True, approvalsReviewer="user",
                         sandbox=dict(type="readOnly", networkAccess=False), cwd="/isolated",
                         model=MODEL, modelProvider="openai", serviceTier=None,
                         approvalPolicy="never", instructionSources=[])
                t.update(isolation or {})
                send(id=2, result=t)
                if isolation:
                    return end()
                read("account/read")
                account = auth or dict(type="chatgpt", planType="prolite", email=None)
                send(id=3, result=dict(requiresOpenaiAuth=True, account=account))
                if auth:
                    return end()
                read("account/rateLimits/read")
                w = dict(usedPercent=used, windowDurationMins=10080, resetsAt=self.now+600)
                limits = dict(primary=w, secondary=None, limitId="codex", planType="prolite",
                              credits=dict(hasCredits=False, unlimited=False), spendControlReached=False,
                              rateLimitReachedType=None, individualLimit=None)
                limits.update(deepcopy(quota or {}))
                if cancel:
                    (self.dir / "cancelled").touch()
                result = dict(rateLimits=deepcopy(limits), rateLimitsByLimitId=dict(codex=limits))
                if edit_limits:
                    edit_limits(result)
                if permission is not OMITTED:
                    result["ordinaryUsageAllowed"] = permission
                send(id=4, result=result)
                # Observe the client, not the fixture: finish even an unexpected fake turn.
                turn = read("turn/start", allow_eof=True)
                if turn is None:
                    end()
                    self.assertTrue(route or expected == 2, "missing turn/start")
                    return
                self.assertTrue((self.dir / "dispatch.json").exists())
                self.assertEqual(json.loads(turn["input"][0]["text"]), self.brief)
                if drop:
                    return end()
                ack = dict(id=5, result=dict(turn=dict(id="turn1", status="inProgress", items=[])))
                answer = dict(packet=self.brief["packet"], claim="moved", column="id",
                              before=1, after=2)
                if unsupported:
                    answer["decision"] = "accept"
                tags = dict(threadId="t", turnId="turn1")
                item = dict(type="agentMessage", id="m", text=json.dumps(answer))
                response = dict(method="item/completed", params=dict(tags, item=item,
                                completedAtMs=self.now*1000))
                counts = dict(totalTokens=93, inputTokens=80, outputTokens=13,
                              reasoningOutputTokens=0, cachedInputTokens=0)
                report = dict(method="thread/tokenUsage/updated", params=dict(tags,
                              tokenUsage=dict(total=counts, last=counts.copy())))
                terminal = dict(method="turn/completed", params=dict(threadId="t",
                                turn=dict(id="turn1", status="completed", items=[item])))
                frames = [ack, response, report, terminal] if usage else [ack, response, terminal]
                if sequence:
                    frames = sequence(*frames)
                end(b"".join(f if isinstance(f, bytes) else json.dumps(f).encode()+b"\n"
                             for f in frames))
                self.assertFalse(route or expected == 2, "unexpected turn/start")
            finally:
                if p.poll() is None:
                    p.kill()

    def assert_refused(self, **settings):
        before = (self.dir / "permit.json").read_bytes()
        for route in (True, False):
            with self.subTest(route=route):
                self.exercise(route=route, expected=2, **settings)
                self.assertEqual(self.admin()["status"], "not dispatched")
                self.assertEqual({p.name: p.read_bytes() for p in self.dir.iterdir()},
                                 {"permit.json": before})

    def test_explicit_denial(self):
        self.assert_refused(permission=False)

    def test_permission_requires_top_level_boolean(self):
        for value in (None, OMITTED, "true", 1, {}, []):
            with self.subTest(value=value):
                self.assert_refused(permission=value)
        self.assert_refused(permission=OMITTED, quota=dict(ordinaryUsageAllowed=True))

    def test_permission_does_not_override_quota(self):
        self.assert_refused(used=75)
        self.exercise(route=True, used=74)
        self.exercise(used=74)
        state = self.admin()
        self.assertEqual((state["status"], state["remaining"]), ("reconcile", 0))
        again = sp.run(self.cmd, env=self.env, cwd=WORK, capture_output=True, timeout=3)
        self.assertEqual((again.returncode, again.stdout), (3, b""))

    def test_quota_disagreement(self):
        for legacy, keyed in [(85, 18), (18, 85), (74, 75), (75, 74), (18, 20), (20, 18)]:
            def change(result):
                result["rateLimits"]["primary"]["usedPercent"] = legacy
                self.assertEqual(result["rateLimitsByLimitId"]["codex"]["primary"]["usedPercent"],
                                 keyed)

            with self.subTest(legacy=legacy, keyed=keyed), tempfile.TemporaryDirectory() as tmp:
                self.dir = Path(tmp)
                self.cmd[2] = self.dir
                self.save()
                self.assert_refused(used=keyed, edit_limits=change)

    def test_quota_views_require_matching_safeguards(self):
        # Includes malformed inputs as robustness cases, not just valid protocol messages.
        for side in ("legacy", "keyed"):
            for path, value in [
                ("limitId", "other"), ("limitId", OMITTED), ("planType", "plus"),
                ("primary", None), ("primary.usedPercent", "18"),
                ("primary.resetsAt", self.now + 601), ("primary.windowDurationMins", 300),
                ("secondary", OMITTED), ("secondary", dict(usedPercent=10,
                    windowDurationMins=300, resetsAt=self.now + 90)),
                ("credits.hasCredits", True), ("credits.unlimited", True),
                ("credits.balance", "1.00"), ("spendControlReached", True),
                ("individualLimit", {}), ("rateLimitReachedType", "rateLimitReached"),
                ("individualLimit", OMITTED), ("rateLimitReachedType", OMITTED),
            ]:
                def change(result):
                    view = (result["rateLimits"] if side == "legacy"
                            else result["rateLimitsByLimitId"]["codex"])
                    *parents, key = path.split(".")
                    for parent in parents:
                        view = view[parent]
                    if value is OMITTED:
                        del view[key]
                    else:
                        view[key] = value

                with self.subTest(side=side, path=path, value=value):
                    self.assert_refused(edit_limits=change)

    def test_both_quota_views_required(self):
        for key in ("rateLimits", "rateLimitsByLimitId"):
            with self.subTest(key=key):
                self.assert_refused(edit_limits=lambda r: r.pop(key))
                self.assert_refused(edit_limits=lambda r: r.update({key: None}))
        self.assert_refused(edit_limits=lambda r: r["rateLimitsByLimitId"].pop("codex"))

    def test_secondary_agreement_is_by_slot(self):
        second = dict(usedPercent=21, windowDurationMins=300, resetsAt=self.now+90)

        def swap(result):
            view = result["rateLimits"]
            view["primary"], view["secondary"] = view["secondary"], view["primary"]

        self.assert_refused(quota=dict(secondary=second), edit_limits=swap)
        for side in ("legacy", "keyed"):
            for key, value in (("usedPercent", 22), ("resetsAt", self.now+91),
                               ("windowDurationMins", 301)):
                def change(result):
                    view = (result["rateLimits"] if side == "legacy"
                            else result["rateLimitsByLimitId"]["codex"])
                    view["secondary"][key] = value

                with self.subTest(side=side, key=key):
                    self.assert_refused(quota=dict(secondary=second), edit_limits=change)

    def test_matching_invalid_windows_are_not_safe(self):
        for slot in ("primary", "secondary"):
            for duration, reset in [(300, self.now-1), (0, self.now+90), (-1, self.now+90)]:
                window = dict(usedPercent=18, windowDurationMins=duration, resetsAt=reset)
                with self.subTest(slot=slot, duration=duration, reset=reset):
                    self.assert_refused(quota={slot: window})

    def test_balance_is_compared_as_optional_text(self):
        for left, right in [(None, OMITTED), (OMITTED, None), ("0", "1"), ("1", "0"),
                            (None, ""), ("", None), (0, 0)]:
            def change(result):
                for view, value in [(result["rateLimits"], left),
                                    (result["rateLimitsByLimitId"]["codex"], right)]:
                    if value is not OMITTED:
                        view["credits"]["balance"] = value

            with self.subTest(left=left, right=right):
                self.assert_refused(edit_limits=change)
        for balance in (None, "", "0.00"):
            credits = dict(hasCredits=False, unlimited=False, balance=balance)
            with self.subTest(balance=balance):
                self.exercise(route=True, quota=dict(credits=credits))

    def test_equivalent_views_ignore_display_metadata(self):
        def change(result):
            legacy = result["rateLimits"]
            legacy["limitName"] = "Display only"
            result["rateLimitsByLimitId"]["image_gen"] = dict(
                limitId="image_gen", primary=dict(usedPercent=85))
            for view in (legacy, result["rateLimitsByLimitId"]["codex"]):
                del view["individualLimit"], view["rateLimitReachedType"]

        quota = dict(secondary=dict(usedPercent=21, windowDurationMins=300, resetsAt=self.now+90),
                     credits=dict(hasCredits=False, unlimited=False, balance="0.00"))
        self.exercise(route=True, quota=quota, edit_limits=change)
        self.exercise(quota=quota, edit_limits=change)
        self.assertEqual(self.admin()["remaining"], 0)

    def test_route_check_does_not_grant_dispatch(self):
        self.exercise(route=True)
        self.exercise(permission=False, expected=2)
        self.assertEqual(self.admin()["status"], "not dispatched")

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

    def test_execution_integrity(self):
        tags = dict(threadId="t", turnId="turn1")
        retry = dict(method="error", params=dict(tags, willRetry=True, error=dict(message="private")))
        reroute = dict(method="model/rerouted", params=dict(tags, fromModel=MODEL,
                       toModel="other", reason="highRiskCyberActivity"))
        for event in (retry, reroute):
            for position in range(5):
                def inject(*frames):
                    if position == 4:
                        ack, answer, usage, terminal = frames
                        return [answer, usage, terminal, event, ack]
                    return [*frames[:position], event, *frames[position:]]

                with self.subTest(event=event["method"], position=position), tempfile.TemporaryDirectory() as tmp:
                    self.dir = Path(tmp)
                    self.cmd[2] = self.dir
                    self.save()
                    self.exercise(expected=3, sequence=inject)
                    reason = b"retry" if event is retry else b"reroute"
                    self.assertEqual(self.diagnostic, b"Result withheld: " + reason + b"\n")
                    status = self.admin()
                    self.assertEqual((status["status"], status["remaining"]), ("reconcile", 0))
                    self.assertEqual(status["meter"]["total_tokens"], 93)
                    self.assertIsNone(status["meter"]["supported"])
                    again = sp.run(self.cmd, env=self.env, cwd=WORK, capture_output=True, timeout=3)
                    self.assertEqual((again.returncode, again.stdout), (3, b""))

    def test_early_completion(self):
        self.exercise(sequence=lambda ack, a, u, t: [a, u, t, ack])
        self.assertEqual(self.admin()["meter"]["supported"]["column"], "id")

    def test_buffered_answer_cannot_supply_missing_evidence(self):
        self.exercise(sequence=lambda ack, a, u, t: [u, t, a, ack])
        self.assertIsNone(self.admin()["meter"]["supported"])

    def test_buffered_answer_conflict(self):
        def conflict(ack, answer, usage, terminal):
            other = deepcopy(answer)
            other["params"]["item"]["text"] = "{}"
            return [answer, usage, terminal, other, ack]

        self.exercise(expected=3, sequence=conflict)
        meter = self.admin()["meter"]
        self.assertIsNone(meter["supported"])
        self.assertEqual(meter["total_tokens"], 93)

    def test_buffered_usage_change_overrides_veto(self):
        def conflict(ack, answer, usage, terminal):
            other = deepcopy(usage)
            other["params"]["tokenUsage"]["total"].update(inputTokens=81, totalTokens=94)
            retry = dict(method="error", params=dict(threadId="t", turnId="turn1",
                         willRetry=True, error=dict(message="retry")))
            return [answer, usage, terminal, retry, other, ack]

        self.exercise(expected=3, sequence=conflict)
        self.assertIsNone(self.admin()["meter"])

    def test_buffered_terminal_conflict(self):
        def conflict(ack, answer, usage, terminal):
            failed = deepcopy(terminal)
            failed["params"]["turn"]["status"] = "failed"
            return [answer, usage, terminal, failed, ack]

        self.exercise(expected=3, sequence=conflict)
        self.assertIsNone(self.admin()["meter"])

    def test_buffered_duplicates(self):
        self.exercise(sequence=lambda ack, a, u, t: [a, u, t, a, u, t, ack])
        meter = self.admin()["meter"]
        self.assertEqual(meter["total_tokens"], 93)
        self.assertEqual(meter["supported"]["column"], "id")

    def test_broken_frame_before_ack(self):
        # Never interpret the suffix of an oversized line as a fresh acknowledgement.
        self.exercise(expected=3, sequence=lambda ack, a, u, t: [a, u, t, b" " * 131072, ack])
        self.assertIsNone(self.admin()["meter"])

    def test_inconsistent_breakdown(self):
        for key in ("cachedInputTokens", "reasoningOutputTokens", "cacheWriteInputTokens"):
            for mode in ("last exceeds total", "regression", "reclassification", "bad residual"):
                def contradict(ack, answer, usage, terminal):
                    extra = deepcopy(usage)
                    counts = extra["params"]["tokenUsage"]
                    if mode != "bad residual":
                        counts["last"][key] = 1
                    if mode != "last exceeds total":
                        counts["total"][key] = 1
                    if mode == "reclassification":
                        return [ack, answer, usage, extra, terminal]
                    if mode == "bad residual":
                        return [ack, answer, extra, terminal]
                    return [ack, answer, extra, usage, terminal]

                with self.subTest(key=key, mode=mode), tempfile.TemporaryDirectory() as tmp:
                    self.dir = Path(tmp)
                    self.cmd[2] = self.dir
                    self.save()
                    self.exercise(expected=3, sequence=contradict)
                    self.assertIsNone(self.admin()["meter"])

    def test_coherent_growth(self):
        def cumulative(ack, answer, usage, terminal):
            extra = deepcopy(usage)
            counts = extra["params"]["tokenUsage"]
            counts["last"].update(inputTokens=4, outputTokens=3, totalTokens=7,
                                  cachedInputTokens=2, reasoningOutputTokens=1)
            counts["total"].update(inputTokens=84, outputTokens=16, totalTokens=100,
                                   cachedInputTokens=2, reasoningOutputTokens=1)
            return [usage, ack, answer, extra, extra, terminal]

        self.exercise(sequence=cumulative)
        meter = self.admin()["meter"]
        self.assertEqual(meter["total_tokens"], 100)
        self.assertEqual(meter["supported"]["column"], "id")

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
