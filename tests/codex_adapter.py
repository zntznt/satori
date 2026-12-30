"""Headless protocol test. No Codex binary, authentication, network or provider."""
from hashlib import sha256
import json
import fcntl
import os
from pathlib import Path
import selectors
import signal
import subprocess as sp
import time
import unittest

import admission
import dispatch

CLI = dispatch.CLI
DRIVER = Path(os.environ["SATORI_TEST_DRIVER"]).resolve()


class Adapter(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare

    def setUp(self):
        dispatch.Dispatch.setUp(self)
        self.prepare("native")
        self.output = self.tmp / "offline-return.json"
        self.preview = self.call("adapter-preview", self.job, "codex")
        self.answer = dict(id=self.task["id"], before="namespace satori",
                           after="namespace satori\n// offline Ω", evidence="Not executed.")

    def approve(self):
        args = [self.job, self.model, DRIVER, str(int(time.time()) + getattr(self, "ttl", 300))]
        flags = ["--included-only"] if getattr(self, "included_only", False) else []
        if getattr(self, "attested", False):
            flags = ["--attest-no-extra-charges"]
        def driver(op, *extra):
            return json.loads(sp.check_output([DRIVER, "work", op, *args, *extra, *flags, "--json"],
                                              cwd=self.tmp, env={}, timeout=5))
        self.plan = driver("coding-plan")
        return driver("approve-coding", self.plan["digest"])

    def configure(self, deny=False):
        self.model = "fixture-model"
        snapshot = admission.Admission.snapshot(self)
        snapshot["session"]["thread"]["id"] = "t"
        snapshot["fleet"]["allowed"] = not deny
        if getattr(self, "included_only", False):
            t = self.plan["terms"]
            snapshot.update(settlement_ready=False, included_only=dict(
                source="offline-control-v2", route=t["route"], locked_until=t["expires"],
                immutable=True, credits_disabled=True, overages_disabled=True,
                alternate_billing_disabled=True))
        if getattr(self, "attested", False):
            snapshot["settlement_ready"] = False
        self.obs = self.job / "offline-observations.json"
        self.obs.write_text(json.dumps(snapshot))
        self.cmd = [DRIVER, self.job, snapshot["consent"], sha256(self.obs.read_bytes()).hexdigest()]
        self.claim = self.job / "coding-launch.json"
        self.turn = self.job / "coding-turn.json"

    def denied(self):
        result = sp.run(self.cmd, input=b"", capture_output=True, cwd=self.tmp, env={}, timeout=5)
        self.assertEqual((result.returncode, result.stdout), (3, b""))

    def inventory(self):
        # Include empty directories and inode identity: a refusal must not
        # silently replace a file with a byte-identical copy.
        return {str(path.relative_to(self.job)): (path.stat().st_ino,
                sha256(path.read_bytes()).hexdigest() if path.is_file() else None)
                for path in self.job.rglob("*")}

    def test_release_boundary(self):
        self.configure()
        before = self.inventory()
        held = self.call("dispatch", self.job, "codex", code=3)
        self.assertIn("live_admission_not_connected", held["holds"])
        self.assertFalse(held["admitted"])
        for op in ("simulate-settlement", "simulate-collect"):
            self.call(op, self.job, code=2)
        self.collect_sim(3)
        self.assertEqual(self.inventory(), before)

    def test_preflight(self):
        self.configure(deny=True)
        before = self.inventory()
        self.denied()
        self.assertEqual(self.inventory(), before)
        self.assertFalse(self.claim.exists() or self.turn.exists())

    def worker(self, p):
        children = Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()
        self.assertEqual(len(children), 1)
        pid = int(children[0])
        self.assertEqual(os.getpgid(pid), pid)
        self.assertEqual(Path(f"/proc/{pid}/environ").read_bytes(), b"")
        self.assertEqual(Path(f"/proc/{pid}/exe").resolve(), DRIVER)
        self.assertEqual(Path(f"/proc/{pid}/cwd").resolve(), self.job)
        return pid

    def stopped(self, pid):
        for _ in range(100):
            try:
                if Path(f"/proc/{pid}/stat").read_text().split(") ")[1][0] == "Z":
                    return
            except (FileNotFoundError, ProcessLookupError):  # exited before open or during read
                return
            time.sleep(.01)
        self.fail("orphan still running")

    def status(self):
        return self.call("dispatch-status", self.job, code=3)

    def test_stalled(self):
        for case in ("deadline", "stopped", "disconnect", "packet"):
            with self.subTest(case=case):
                self.fresh_job()
                self.ttl = 2 if case == "deadline" else 300
                self.configure()
                with sp.Popen(self.cmd, stdin=sp.PIPE, stdout=sp.PIPE, cwd=self.tmp,
                              env={"UNWANTED": "must not reach child"}) as p:
                    try:
                        with selectors.DefaultSelector() as sel:
                            sel.register(p.stdout, selectors.EVENT_READ)
                            self.assertTrue(sel.select(5))
                        self.assertEqual(json.loads(p.stdout.readline())["method"], "initialize")
                        pid = self.worker(p)
                        self.assertEqual(self.status()["process"], "supervising")
                        if case == "stopped":
                            os.kill(pid, signal.SIGSTOP)
                            self.assertEqual(self.call("cancel", self.job, code=3)["process"], "cancelling")
                        if case == "packet":
                            packet = self.job / "packet.json"
                            packet.write_bytes(packet.read_bytes() + b" ")
                        if case in ("disconnect", "packet"):
                            p.stdin.close()
                        self.assertEqual(p.wait(timeout=5), 3)
                        self.assertFalse(Path(f"/proc/{pid}").exists())
                    finally:
                        if p.poll() is None:
                            p.kill()
                expected = dict(deadline="timeout", stopped="cancelled", disconnect="failed", packet="inspect")
                self.assertEqual(self.status()["process"], expected[case])
                self.assertFalse(self.turn.exists() or self.output.exists())
                self.denied()

    def test_competing(self):
        self.configure()
        procs = [sp.Popen(self.cmd, stdin=sp.PIPE, stdout=sp.PIPE, cwd=self.tmp, env={}) for _ in range(2)]
        try:
            with selectors.DefaultSelector() as sel:
                for p in procs:
                    sel.register(p.stdout, selectors.EVENT_READ)
                lines = []
                while len(lines) < 2:
                    ready = sel.select(5)
                    self.assertTrue(ready)
                    for key, _ in ready:
                        lines.append(key.fileobj.readline())
                        sel.unregister(key.fileobj)
            self.assertEqual(sum(bool(line) for line in lines), 1)
            self.call("cancel", self.job, code=3)
            for p in procs:
                self.assertEqual(p.wait(timeout=3), 3)
            self.assertEqual(self.status()["process"], "cancelled")
        finally:
            for p in procs:
                if p.poll() is None:
                    p.kill()
                p.communicate(timeout=3)

    def interactive(self, replies, events, mode):
        # Drive each handshake step in order. No recorded assistant answer is
        # available until we see the actual assignment and source on the wire.
        with sp.Popen(self.cmd, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE,
                      cwd=self.tmp, env={}, bufsize=0) as p, selectors.DefaultSelector() as sel:
            sel.register(p.stdout, selectors.EVENT_READ)
            wire = bytearray()
            def read(method):
                self.assertTrue(sel.select(5), "timeout waiting for " + method)
                line = p.stdout.readline()
                wire.extend(line)
                msg = json.loads(line)
                self.assertEqual(msg["method"], method)
                return msg.get("params")
            def send(msg):
                p.stdin.write(json.dumps(msg).encode() + b"\n")
            try:
                read("initialize")
                pid = self.worker(p)
                send(replies[0])
                read("initialized")
                for method, reply in zip(("thread/start", "account/read", "account/rateLimits/read"), replies[1:]):
                    read(method)
                    if method == "account/rateLimits/read":
                        self.assertTrue(self.claim.exists())
                        self.assertFalse(self.turn.exists())
                        self.assertNotIn(self.task["id"].encode(), wire)
                        self.assertNotIn(b"namespace satori", wire)
                        if mode == "kill_before":
                            p.kill()
                            p.wait(timeout=5)
                            self.stopped(pid)
                            return
                        if mode == "cancel":
                            self.call("cancel", self.job, code=3)
                            self.assertEqual(p.wait(timeout=3), 3)
                            self.assertEqual(p.stdout.read(), b"")
                            return
                        if mode == "blocked_write":
                            fcntl.fcntl(p.stdout, fcntl.F_SETPIPE_SZ, 4096)
                            send(reply)
                            self.assertTrue(sel.select(3))
                            self.assertTrue(self.turn.exists())
                            self.assertEqual(self.status()["process"], "supervising")
                            self.call("cancel", self.job, code=3)
                            self.assertEqual(p.wait(timeout=3), 3)
                            self.assertEqual(self.status()["process"], "cancelled")
                            self.stopped(pid)
                            return
                        if mode == "drift":
                            self.file.write_text("changed")
                        if mode == "evidence":
                            self.obs.write_bytes(self.obs.read_bytes() + b" ")
                        if mode == "interactive":
                            self.denied()
                    send(reply)
                if mode in ("drift", "evidence"):
                    out, err = p.communicate(timeout=5)
                    self.assertEqual((p.returncode, out), (3, b""), err)
                    return
                body = json.loads(read("turn/start")["input"][0]["text"])
                record = json.loads(self.turn.read_bytes())
                self.assertEqual(record["launch"], sha256(self.claim.read_bytes()).hexdigest())
                self.assertEqual(record["request"], sha256(wire.splitlines()[-1]).hexdigest())
                self.assertEqual(record["payload"], self.preview["payload_digest"])
                self.assertEqual(record["thread"], "t")
                if mode == "cancel_after":
                    self.call("cancel", self.job, code=3)
                    self.assertEqual(p.wait(timeout=3), 3)
                    self.assertEqual(self.status()["process"], "cancelled")
                    self.stopped(pid)
                    return
                if mode == "kill_after":
                    p.kill()
                    p.wait(timeout=5)
                    self.stopped(pid)
                    return
                anchor = '    out.push("Next: '
                self.assertEqual(body["source"].count(anchor), 1)
                edit = dict(id=body["assignment"]["id"], before=anchor,
                            after='    out.push("Candidate: ${r.snapshot.files.candidate}\\n")\n'+anchor,
                            evidence="Simulated edit only")
                events[1]["params"]["item"]["text"] = json.dumps(edit)
                for event in events:
                    send(event)
                out, err = p.communicate(timeout=5)
                return sp.CompletedProcess(p.args, p.returncode, bytes(wire)+out, err)
            finally:
                if p.poll() is None:
                    p.kill()

    def run_session(self, *, edits=None, mode="ok", success=False):
        self.configure()
        window = dict(usedPercent=5, windowDurationMins=300, resetsAt=int(time.time())+600)
        bucket = dict(primary=window, secondary=None, limitId="codex", planType="plus",
                      credits=dict(hasCredits=False, unlimited=False), spendControlReached=False)
        start = dict(thread=dict(id="t", ephemeral=True, turns=[]), model="fixture-model",
                     modelProvider="openai", approvalPolicy="never", cwd="/offline", serviceTier=None,
                     sandbox=dict(type="readOnly", networkAccess=False), instructionSources=[],
                     isolatedDynamicTools=mode != "unsafe")
        replies = [dict(id=1, result=dict(userAgent="offline")), dict(id=2, result=start),
                   dict(id=3, result=dict(account=dict(type="chatgpt", planType="plus"))),
                   dict(id=4, result=dict(ordinaryUsageAllowed=mode != "quota",
                        rateLimits=bucket, rateLimitsByLimitId=dict(codex=bucket)))]
        if mode == "plan":
            replies[2]["result"]["account"]["planType"] = "pro"
        if mode == "thread":
            start["thread"]["id"] = "unexpected"
        if mode == "model":
            start["model"] = "other-model"
        edit = dict(self.answer, **(edits or {}))
        tags = dict(threadId="t", turnId="one")
        item = dict(type="agentMessage", text=json.dumps(edit), id="message")
        if mode == "tool":
            item["type"] = "commandExecution"
        ack = dict(id=5, result=dict(turn=dict(id="one", status="inProgress")))
        answer = dict(method="item/completed", params=dict(tags, item=item))
        counts = dict(totalTokens=120, inputTokens=80, outputTokens=40,
                      reasoningOutputTokens=0, cachedInputTokens=0)
        meter = dict(method="thread/tokenUsage/updated",
                     params=dict(tags, tokenUsage=dict(total=counts, last=counts)))
        terminal = dict(method="turn/completed",
                        params=dict(threadId="t", turn=dict(id="one", status="completed")))
        events = [ack, answer, meter, terminal]
        if mode == "oversize":
            answer["params"]["item"]["text"] = "x" * 140000
        if mode == "early":
            events = [answer, ack, meter, terminal]
        elif mode == "duplicate":
            events.insert(2, answer)
        elif mode == "bad_meter":
            counts["inputTokens"] = -1
        elif mode == "foreign_thread":
            meter["params"]["threadId"] = "other-thread"
        elif mode == "zero_meter":
            counts.update(totalTokens=0, inputTokens=0, outputTokens=0)
        elif mode == "foreign_meter":
            meter["params"]["turnId"] = "different"
        elif mode == "missing":
            events.remove(meter)
        elif mode == "retry":
            events.insert(1, dict(method="error", params=dict(tags, willRetry=True, error=dict(message="retry"))))
        elif mode == "lost":
            events.pop()
        elif mode == "wrong":
            terminal["params"]["turn"]["id"] = "different"
        messages = b"".join(json.dumps(x).encode()+b"\n" for x in replies+events)
        if mode in ("interactive", "cancel", "drift", "evidence", "kill_before", "kill_after", "cancel_after", "blocked_write"):
            result = self.interactive(replies, events, mode)
            self.denied()
            if mode != "interactive":
                self.assertEqual(self.turn.exists(), mode in ("kill_after", "cancel_after", "blocked_write"))
                status = self.call("dispatch-status", self.job, code=3)
                if mode.startswith("kill"):
                    self.assertEqual(status["process"], "inspect")
                self.assertEqual(status["turn_spent"], self.turn.exists())
                self.assertTrue(status["launch_spent"])
                self.assertEqual(status["status"], "turn_reserved" if self.turn.exists() else "setup_only")
                self.assertFalse(status["admitted"] or status["retry"] or self.output.exists())
                return
        else:
            result = sp.run(self.cmd, input=messages, capture_output=True, timeout=10,
                            cwd=self.tmp, env={})
        if mode == "interactive":
            self.check_disclosure(result.stdout)
        frames = [json.loads(x) for x in result.stdout.splitlines()]
        if mode in ("unsafe", "plan", "thread", "model", "quota"):
            self.assertFalse(self.turn.exists())
            self.assertNotIn(self.task["id"].encode(), result.stdout)
            self.assertNotIn("turn/start", [x["method"] for x in frames])
        else:
            self.assertEqual([x["method"] for x in frames], ["initialize", "initialized", "thread/start",
                             "account/read", "account/rateLimits/read", "turn/start"])
            thread = frames[2]["params"]
            self.assertEqual(thread["baseInstructions"], self.preview["instructions"])
            self.assertEqual(thread["developerInstructions"], self.preview["rules"])
            self.assertTrue(thread["ephemeral"] and thread["isolatedDynamicTools"])
            self.assertFalse(thread["allowProviderModelFallback"])
            self.assertEqual(thread["dynamicTools"], [])
            self.assertEqual(thread["environments"], [])
            if os.getenv("SATORI_CODEX_SCHEMA"):
                root = Path(os.environ["SATORI_CODEX_SCHEMA"])
                for index, name in ((0, "v1/InitializeParams"), (2, "v2/ThreadStartParams"),
                                    (3, "v2/GetAccountParams"), (4, "v2/NullableGetAccountRateLimitsParams"),
                                    (5, "v2/TurnStartParams")):
                    schema = json.loads((root / (name + ".json")).read_text())
                    if index == 4:
                        schema = schema["definitions"]["GetAccountRateLimitsParams"]
                    fields = set(frames[index]["params"])
                    self.assertFalse(fields - set(schema.get("properties", {})), name)
                    self.assertFalse(set(schema.get("required", [])) - fields, name)
            turn = frames[-1]["params"]
            self.assertFalse(turn["outputSchema"]["additionalProperties"])
            body = turn["input"][0]["text"]
            self.assertEqual(sha256(body.encode()).hexdigest(), self.preview["payload_digest"])
            self.assertEqual(json.loads(body), dict(assignment=self.task, source=self.file.read_text()))
            self.assertNotIn(str(self.job), body)
        self.assertEqual(result.returncode, 0 if success else 3, mode)
        self.assertFalse(self.output.exists(), "no early copy outside the ledger")
        if self.turn.exists():
            self.request_digest = sha256(result.stdout.splitlines()[-1]).hexdigest()
        self.assertEqual(self.status()["process"], "simulated" if success else "failed")
        self.assertFalse((self.job / "launch.json").exists())
        self.assertFalse(list(self.inbox.iterdir()))

    def test_boundary(self):
        for mode in ("cancel", "evidence", "kill_before", "kill_after", "cancel_after", "blocked_write", "drift"):
            with self.subTest(mode=mode):
                self.fresh_job()
                self.run_session(mode=mode)

    def fresh_job(self):
        self.job = self.tmp / str(time.monotonic_ns())
        self.job.mkdir(mode=0o700)
        self.inbox = self.job / "inbox"
        self.prepare("native")
        self.preview = self.call("adapter-preview", self.job, "codex")

    def coding_project(self, target, source, objective, acceptance):
        self.base = self.tmp / ("outside project " + Path(target).name)
        self.file = self.base / target
        self.file.parent.mkdir(parents=True)
        self.file.write_text(source)
        self.order = self.tmp / "order.json"
        self.spec = dict(file=target, objective=objective, constraints="Keep the public API.",
                         acceptance=acceptance)
        self.order.write_text(json.dumps(self.spec))
        self.task = self.call("assign-coding", self.base, "external-task", self.order)
        self.assertEqual(self.task["version"], "satori-assignment-v3")
        self.assertEqual(self.task["check"], "manual-review-only-v1")
        self.assignment.write_text(json.dumps(self.task))

    def test_coding_orders(self):
        cases = [
            ("lib/math/mean.py", "def mean(xs):\n    return sum(xs)/len(xs)\n",
             "Handle an empty sample.", "An empty sample returns None.",
             "sum(xs)/len(xs)", "sum(xs)/len(xs) if xs else None"),
            ("label.js", "export const label = n => n + ' items';\n",
             "Use singular for one item.", "Keep plural for zero and two.",
             "' items'", "(n === 1 ? ' item' : ' items')"),
        ]
        self.attested = True
        for target, source, objective, acceptance, before, after in cases:
            with self.subTest(target=target):
                self.coding_project(target, source, objective, acceptance)
                (self.base / "private.txt").write_text("not in scope")
                self.fresh_job()
                packet = self.job / "delivery"
                self.assertEqual({str(f.relative_to(packet)) for f in packet.rglob("*")},
                                 {"assignment.json", "instructions.txt", "source", "source/target.txt"})
                self.assertNotIn("Blood", self.preview["instructions"])
                self.answer = dict(id=self.task["id"], before=before, after=after, evidence="Not run.")
                self.run_session(success=True)
                self.collect_sim()
                self.assertEqual(self.status()["collection"], "review")
                data = (self.inbox / "proposal.json").read_bytes()
                self.assertEqual(json.loads(data)["file"], target)
                self.assertEqual(json.loads(data)["replacement"], source.replace(before, after))
                error = self.call("authorize", self.base, self.assignment, sha256(data).hexdigest(),
                                  str(self.deadline), self.inbox, code=2)
                self.assertIn("manual review only", error["error"])
                self.assertEqual(self.file.read_text(), source)

    def test_coding_scope(self):
        self.coding_project("lib/x.rs", "fn x() {}", "Document x", "Explain x")
        (self.base / "linked").symlink_to(self.file.parent)
        (self.base / "alias").symlink_to(self.file)
        for name in ["../order.json", str(self.file), "lib//x.rs", "lib/./x.rs",
                     ".env", "linked/x.rs", "alias", "lib/../lib/x.rs"]:
            self.order.write_text(json.dumps(dict(self.spec, file=name)))
            self.call("assign-coding", self.base, "bad", self.order, code=2)
        self.order.write_text(json.dumps(dict(self.spec, check="run")))
        self.call("assign-coding", self.base, "bad", self.order, code=2)
        self.order.write_text(json.dumps(self.spec))
        self.job = self.tmp / "unused"
        self.job.mkdir(mode=0o700)
        self.prepare("manual", code=2)
        self.fresh_job()
        self.call("dispatch", self.job, "fixture-v1", code=2)
        extra = self.job / "delivery/source/extra"
        extra.write_text("unlisted")
        self.call("adapter-preview", self.job, "codex", code=2)
        extra.unlink()
        self.file.write_text("changed")
        self.call("adapter-preview", self.job, "codex", code=2)
        for bad in [b" ", b"a\0b", b"\xff", b"a" * 65537]:
            self.file.write_bytes(bad)
            self.call("assign-coding", self.base, "bad", self.order, code=2)

    def test_release_hold(self):
        self.assertFalse(self.preview["authorized"])
        self.assertEqual(self.preview["source_digest"], sha256(self.file.read_bytes()).hexdigest())
        self.assertNotIn("source", self.preview)
        held = self.call("dispatch", self.job, "codex", code=3)
        self.assertEqual((held["status"], held["launch"]), ("blocked", "not_launched"))
        self.assertEqual(self.call("dispatch-status", self.job, code=3)["status"], "prepared")
        self.assertFalse((self.job / "launch.json").exists())
        self.assertFalse((self.job / "coding-launch.json").exists())
        self.assertFalse((self.job / "coding-turn.json").exists())
        self.call("adapter-preview", self.job, "anything", code=2)
        self.file.write_text("changed")
        self.call("adapter-preview", self.job, "codex", code=2)

    def test_evidence(self):
        self.run_session(success=True)
        end = json.loads((self.job / "coding-completion.json").read_bytes())
        for name, field in (("launch", "launch"), ("turn", "reservation"), ("reply", "receipt")):
            self.assertEqual(end[field], sha256((self.job / f"coding-{name}.json").read_bytes()).hexdigest())
        self.assertEqual(self.call("collect", self.job, code=3)["process"], "simulated")
        self.assertEqual(self.status()["policy"], "coding-v1-offline")
        self.assertEqual(json.loads((self.job / "coding-reply.json").read_bytes())["tokens"], 120)
        self.assertFalse(list(self.inbox.iterdir()))
        (self.job / "coding-proposal.json").write_text("{}")
        self.assertEqual(self.status()["process"], "inspect")
        self.assertEqual(self.status()["reported_tokens"], 120)
        self.settle(self.witness())
        self.assertEqual(self.status()["usage"], "simulated")
        self.collect_sim(3)
        self.denied()

    def witness(self, **changes):
        # Test peer observed the actual request line and chose the turn and
        # token count. Do not derive them from the worker's result.
        data = dict(source="offline-peer-v1", reference=sha256(b"peer-1").hexdigest(),
                    launch=sha256(self.claim.read_bytes()).hexdigest(),
                    reservation=sha256(self.turn.read_bytes()).hexdigest(),
                    request=self.request_digest, thread="t", turn="one",
                    tokens=120, observed_at=int(time.time()))
        return dict(data, **changes)

    def settle(self, evidence, code=0):
        path = self.tmp / "peer.json"
        path.write_text(json.dumps(evidence))
        result = sp.run([DRIVER, "simulate-settlement", self.job, path], cwd=self.tmp,
                        capture_output=True, timeout=5, env={})
        self.assertEqual(result.returncode, code, result.stderr[:160])
        self.assertFalse(self.status()["provider_confirmed"])

    def collect_sim(self, code=0):
        result = sp.run([DRIVER, "simulate-collect", self.job], cwd=self.tmp,
                        capture_output=True, timeout=5, env={})
        self.assertEqual(result.returncode, code, result.stderr[:160])

    def release_simulation(self):
        self.assertEqual(self.status()["usage"], "reported")
        self.collect_sim(3)
        self.settle(self.witness())
        self.assertEqual(self.status()["usage"], "simulated")
        self.assertFalse(list(self.inbox.iterdir()))
        self.collect_sim()
        self.assertEqual(self.status()["collection"], "review")
        self.output = self.inbox / "proposal.json"

    def test_settlement_binding(self):
        self.run_session(success=True)
        for change in (dict(observed_at=0), dict(observed_at=int(time.time())+300),
                       dict(source="provider"), dict(request="0"*64), dict(thread="other"),
                       dict(launch="1"*64), dict(reservation="2"*64), dict(tokens=0), dict(extra=True)):
            self.settle(self.witness(**change), 3)
            self.assertEqual(self.status()["usage"], "reported")
        self.collect_sim(3)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_conflicting_usage(self):
        self.run_session(success=True)
        self.settle(self.witness(tokens=121), 3)
        self.assertEqual(self.status()["usage"], "conflict")
        self.settle(self.witness(), 3)
        self.collect_sim(3)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_settlement_replay(self):
        self.run_session(success=True)
        witness = self.witness()
        self.settle(witness)
        record = self.job / "coding-settlement.json"
        before = record.read_bytes()
        self.settle(witness)
        self.settle(dict(witness, reference="0"*64), 3)
        self.assertEqual(record.read_bytes(), before)
        self.assertEqual(self.status()["usage"], "conflict")
        self.collect_sim(3)
        self.denied()

    def test_unknown_delivery(self):
        self.run_session(mode="lost")
        self.assertEqual(self.status()["usage"], "unknown")
        self.assertIsNone(self.status()["reported_tokens"])
        self.collect_sim(3)
        self.settle(self.witness())
        self.assertEqual(self.status()["usage"], "simulated")
        self.assertEqual(self.status()["process"], "failed")
        self.collect_sim(3)
        self.denied()

    def test_invalid_proposal_usage(self):
        self.run_session(edits=dict(id="other"))
        self.assertEqual(self.status()["usage"], "reported")
        self.settle(self.witness())
        self.assertEqual(self.status()["usage"], "simulated")
        self.collect_sim(3)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_collection_recovery(self):
        self.run_session(success=True)
        self.settle(self.witness())
        # Reproduce a crash after private publication, before the receipt.
        proposal = (self.job / "coding-proposal.json").read_bytes()
        settlement = (self.job / "coding-settlement.json").read_bytes()
        intent = dict(settlement=sha256(settlement).hexdigest(), proposal=sha256(proposal).hexdigest())
        (self.job / "coding-review.json").write_text(json.dumps(intent, separators=(",", ":")))
        path = self.inbox / "proposal.json"
        path.write_bytes(proposal)
        inode = path.stat().st_ino
        self.assertEqual(self.status()["collection"], "interrupted")
        self.collect_sim()
        self.assertEqual(self.status()["collection"], "review")
        receipt = self.job / "coding-collected.json"
        original = receipt.stat().st_ino
        self.collect_sim()
        self.assertEqual((path.stat().st_ino, receipt.stat().st_ino), (inode, original))
        path.write_text("{}")
        self.collect_sim(3)
        self.assertEqual(self.status()["collection"], "inspect")
        self.denied()

    def test_attested_review_and_dispute(self):
        self.attested = True
        for mode in ("missing", "ok"):
            self.fresh_job()
            self.run_session(mode=mode, success=True)
            self.collect_sim()
            status = self.status()
            self.assertEqual(status["policy"], "coding-v3-owner-attested-offline")
            self.assertEqual(status["collection"], "review")
            self.assertEqual(status["usage"], "unknown" if mode == "missing" else "reported")
            self.assertTrue(status["accounting_unresolved"] and status["autonomy_blocked"])
            self.assertFalse(status["retry"] or status["admitted"] or status["provider_confirmed"])
            self.denied()
            if mode == "ok":
                self.settle(self.witness(tokens=121), 3)
            else:
                self.obs.write_bytes(self.obs.read_bytes() + b" ")
            self.assertEqual(self.status()["collection"], "quarantined")
            self.collect_sim(3)

    def test_attested_refusals(self):
        self.attested = True
        self.configure(deny=True)
        self.denied()
        self.assertFalse(self.claim.exists())
        for mode in ("lost", "bad_meter", "cancel_after", "unsafe"):
            self.fresh_job()
            self.run_session(mode=mode)
            self.collect_sim(3)
            self.assertFalse(list(self.inbox.iterdir()))
            self.denied()

    def test_included_only_private_review(self):
        self.included_only = True
        for mode, usage, tokens in [("ok", "reported", 120), ("missing", "unknown", None)]:
            with self.subTest(mode=mode):
                self.fresh_job()
                self.run_session(mode=mode, success=True)
                self.assertFalse((self.job / "coding-settlement.json").exists())
                self.assertEqual(self.status()["collection"], "withheld")
                self.collect_sim()
                self.denied()
                status = self.status()
                self.assertEqual(status["policy"], "coding-v2-included-only-offline")
                self.assertEqual(status["usage"], usage)
                self.assertEqual(status["reported_tokens"], tokens)
                self.assertEqual(status["collection"], "review")
                self.assertTrue(status["accounting_unresolved"] and status["autonomy_blocked"])
                self.assertTrue(status["turn_spent"] and status["launch_spent"])
                self.assertFalse(status["retry"] or status["admitted"] or status["provider_confirmed"])
                self.assertEqual([p.name for p in self.inbox.iterdir()], ["proposal.json"])
                before = self.inventory()
                self.collect_sim()
                self.assertEqual(self.inventory(), before)
                self.settle(self.witness())
                self.assertEqual(self.status()["usage"], "simulated")
                self.assertEqual(self.status()["collection"], "review")
                self.assertTrue(self.status()["autonomy_blocked"])
                self.collect_sim()

    def test_included_only_refusals(self):
        self.included_only = True
        for mode in ("lost", "bad_meter", "foreign_meter", "foreign_thread", "zero_meter", "retry",
                     "duplicate", "wrong", "kill_before", "kill_after", "cancel", "cancel_after"):
            with self.subTest(mode=mode):
                self.fresh_job()
                self.run_session(mode=mode)
                self.collect_sim(3)
                self.assertFalse(list(self.inbox.iterdir()))
                self.denied()

    def test_included_only_blocked(self):
        self.included_only = True
        for prop in ("bounds", "prior", "fallback"):
            self.fresh_job()
            self.configure()
            snapshot = json.loads(self.obs.read_bytes())
            if prop == "bounds":
                snapshot["included_only"]["immutable"] = False
            else:
                snapshot["prior_work_resolved" if prop == "prior" else "paid_fallback_off"] = False
            self.obs.write_text(json.dumps(snapshot))
            self.cmd[-1] = sha256(self.obs.read_bytes()).hexdigest()
            self.denied()
            self.assertFalse(self.claim.exists())
        self.fresh_job()
        self.run_session(mode="evidence")
        self.assertFalse(self.turn.exists())

    def test_included_only_quarantine(self):
        self.included_only = True
        for reason in ("conflict", "billing"):
            self.fresh_job()
            self.run_session(success=True)
            self.collect_sim()
            if reason == "conflict":
                self.settle(self.witness(tokens=121), 3)
            else:
                self.obs.write_bytes(self.obs.read_bytes() + b" ")
            self.assertTrue(self.status()["quarantine"])
            self.assertEqual(self.status()["collection"], "quarantined")
            self.collect_sim(3)
            self.denied()

    def test_included_only_stale_or_invalid(self):
        self.included_only = True
        self.run_session(edits=dict(id="other"))
        self.collect_sim(3)
        self.assertEqual(self.status()["usage"], "reported")
        self.fresh_job()
        self.run_session(success=True)
        self.file.write_text("changed")
        self.collect_sim(3)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_included_only_recovery(self):
        self.included_only = True
        self.run_session(success=True)
        proposal = (self.job / "coding-proposal.json").read_bytes()
        completion = (self.job / "coding-completion.json").read_bytes()
        intent = dict(policy=self.plan["terms"]["policy"], completion=sha256(completion).hexdigest(),
                      proposal=sha256(proposal).hexdigest())
        (self.job / "coding-review.json").write_text(json.dumps(intent, separators=(",", ":")))
        self.assertEqual(self.status()["collection"], "interrupted")
        cmd = [DRIVER, "simulate-collect", self.job]
        with sp.Popen(cmd, env={}, cwd=self.tmp) as first:
            self.collect_sim()
            self.assertEqual(first.wait(timeout=5), 0)
        self.assertEqual(self.status()["collection"], "review")
        self.assertEqual((self.inbox / "proposal.json").read_bytes(), proposal)
        self.denied()

    def test_stale_base(self):
        self.run_session(success=True)
        self.settle(self.witness())
        self.file.write_text("changed")
        self.collect_sim(3)
        self.assertFalse(list(self.inbox.iterdir()))

    def test_roundtrip(self):
        self.run_session(success=True)
        self.release_simulation()
        proposal = json.loads(self.output.read_bytes())
        expected = self.file.read_text().replace(self.answer["before"], self.answer["after"])
        self.assertEqual(proposal["replacement"], expected)
        self.assertEqual(proposal["origin"], "codex-replay")
        self.assertEqual(proposal["digest"], sha256(expected.encode()).hexdigest())
        review = self.call("import", self.base, self.assignment, self.output, self.box)
        self.assertFalse(review["authorized"] or review["verified"])

    def check_disclosure(self, wire):
        # Compare the complete outbound exchange to the reviewed plan,
        # independently of the worker's JSON decoder and reservation writer.
        consent = (self.job / "coding-consent.json").read_bytes()
        self.assertEqual(sha256(consent).hexdigest(), self.cmd[2])
        self.assertEqual(json.loads(consent)["reviewed"], self.plan["digest"])
        terms = self.plan["terms"]
        self.assertEqual(json.loads(consent)["terms"], terms)
        self.assertEqual(terms["packet"], sha256((self.job / "packet.json").read_bytes()).hexdigest())
        self.assertEqual(terms["source"], sha256(self.file.read_bytes()).hexdigest())
        self.assertEqual(terms["assignment"], self.task["id"])
        self.assertEqual(terms["turns"], 1)
        self.assertEqual(terms["supervisor"], sha256(DRIVER.read_bytes()).hexdigest())
        self.assertEqual(terms["harness_digest"], terms["supervisor"])
        frames = [json.loads(line) for line in wire.splitlines()]
        self.assertEqual(len(frames), 6)
        self.assertEqual(frames[:5], [
            dict(id=1, method="initialize", params=dict(
                clientInfo=dict(name="satori_pilot", version="0.1.0"),
                capabilities=dict(experimentalApi=True))),
            dict(method="initialized", params={}),
            dict(id=2, method="thread/start", params=dict(
                ephemeral=True, isolatedDynamicTools=True, environments=[], dynamicTools=[],
                allowProviderModelFallback=False, approvalPolicy="never", sandbox="read-only",
                modelProvider="openai", model=terms["model"], baseInstructions=terms["instructions"],
                developerInstructions=terms["rules"])),
            dict(id=3, method="account/read", params=dict(refreshToken=False)),
            dict(id=4, method="account/rateLimits/read", params={}),
        ])
        params = frames[5]["params"]
        text = params["input"][0]["text"]
        self.assertEqual(sha256(text.encode()).hexdigest(), terms["payload"])
        schema = json.dumps(params["outputSchema"], separators=(",", ":")).encode()
        self.assertEqual(sha256(schema).hexdigest(), terms["schema"])
        self.assertEqual(frames[5], dict(id=5, method="turn/start", params=dict(
            threadId="t", environments=[], input=[dict(type="text", text=text)],
            outputSchema=params["outputSchema"])))
        self.assertNotIn(b"private-canary-5d4", wire)
        self.assertNotIn(str(self.tmp).encode(), wire)

    def test_interactive(self):
        original = self.file.read_text()
        self.file.write_text("".join(line for line in original.splitlines(True)
                                     if 'out.push("Candidate:' not in line))
        self.task = self.call("assign", self.base, "fresh-case")
        self.assignment.write_text(json.dumps(self.task))
        self.job = self.tmp / "fresh"
        self.job.mkdir(mode=0o700)
        self.inbox = self.job / "inbox"
        self.prepare("native")
        self.preview = self.call("adapter-preview", self.job, "codex")
        (self.job / "owner-only.txt").write_text("private-canary-5d4")
        before = self.file.read_bytes()
        self.run_session(mode="interactive", success=True)
        self.assertEqual(self.status()["reported_tokens"], 120)
        self.release_simulation()
        final = self.status()
        self.assertEqual((final["process"], final["usage"], final["collection"]),
                         ("simulated", "simulated", "review"))
        self.assertFalse(final["provider_confirmed"] or final["retry"] or final["admitted"])
        self.assertEqual([p.name for p in self.inbox.iterdir()], ["proposal.json"])
        retained = self.inventory()
        self.denied()
        self.collect_sim()
        self.assertEqual(self.call("collect", self.job, code=3), final)
        self.assertEqual(self.inventory(), retained)
        self.assertEqual(self.file.read_bytes(), before)
        proposal = json.loads(self.output.read_bytes())
        self.assertEqual(proposal["replacement"], original)
        review = self.call("import", self.base, self.assignment, self.output, self.box)
        self.assertNotEqual(review["base"], review["candidate"])
        self.assertFalse(review["verified"] or review["authorized"])
        self.assertEqual(review["proposal"], sha256(self.output.read_bytes()).hexdigest())
        self.assertEqual(self.file.read_bytes(), before)
        # Retain only non-sensitive digests and verdicts, never raw frames.
        if os.getenv("SATORI_TEST_PROOF"):
            proof = dict(mode="offline", frames=6, request=self.request_digest,
                         payload=self.plan["terms"]["payload"], proposal=review["proposal"],
                         base=review["base"], candidate=review["candidate"], status=final,
                         driver=self.plan["terms"]["supervisor"], release=sha256(CLI.read_bytes()).hexdigest())
            with open(os.environ["SATORI_TEST_PROOF"], "x") as f:
                json.dump(proof, f, indent=2)
                f.write("\n")

    def test_early(self):
        self.run_session(mode="early", success=True)

    def test_refusals(self):
        for mode in ("unsafe", "plan", "thread", "model", "quota", "oversize", "duplicate", "missing", "tool", "retry", "lost", "wrong"):
            with self.subTest(mode=mode):
                self.fresh_job()
                self.run_session(mode=mode)

    def test_invalid_edits(self):
        for edit in (dict(id="other"), dict(before=""), dict(before="not-present-123"),
                     dict(before="fn "), dict(after="namespace satori"), dict(evidence=" "),
                     dict(evidence="a"*5000), dict(command="not allowed")):
            with self.subTest(fields=list(edit)):
                self.fresh_job()
                self.run_session(edits=edit)


if __name__ == "__main__":
    unittest.main()
