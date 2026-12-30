"""Independent offline qualification peer. Linux; pass an absolute path to the test binary."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import tempfile
import time

# Independent expectations, not copied from a controller transcript.
INIT = {"id": 1, "method": "initialize", "params": {
    "clientInfo": {"name": "satori-qualify", "version": "1"},
    "capabilities": {"experimentalApi": True}}}
HELLO = {"id": 1, "result": {"userAgent": "codex/0.180.0", "codexHome": "/mock/home",
                             "platformFamily": "unix", "platformOs": "linux"}}
ACK = {"method": "initialized"}
START = {"id": 2, "method": "thread/start", "params": {
    "ephemeral": True, "isolatedDynamicTools": True, "environments": [], "dynamicTools": [],
    "baseInstructions": "Offline qualification only.", "developerInstructions": "No tools.",
    "approvalPolicy": "never", "sandbox": "read-only", "modelProvider": "openai",
    "model": "mock-v1", "cwd": "/mock/work"}}
THREAD = {"id": "t1", "ephemeral": True}
EVENT = {"method": "thread/started", "params": {"thread": THREAD}}
PROPERTIES = {"thread": THREAD, "isolatedDynamicTools": True, "model": "mock-v1",
              "modelProvider": "openai", "cwd": "/mock/work", "instructionSources": [],
              "approvalPolicy": "never", "sandbox": {"type": "readOnly", "networkAccess": False},
              "serviceTier": None, "reasoningEffort": "medium"}
RESULT = {"id": 2, "result": PROPERTIES}
HOST = ("files", "config", "peers", "channels", "binary")
ACCOUNT = ("login", "route", "quota", "included")
POST = ("reaped", "clean")
RECORDS = ("reserved.json", "report.json", "commit")
DEADLINE = 5


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def encode(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate output field")
    return obj


def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def same(actual, expected, label):
    # Python considers True == 1; the contract does not.
    require(encode(actual) == encode(expected), f"{label}: got {actual!r}, expected {expected!r}")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture(d):
    d.mkdir(mode=0o700)
    (d / "candidate.json").write_bytes(encode(dict(profile="isolated-reader-v1", host="h1",
                                                 binary="b1", config="c1", route="a1")))
    ids = dict(attempt="p1", binding=digest(d / "candidate.json"))
    future = int(time.time()) + 600
    (d / "permit.json").write_bytes(encode(dict(ids, expires=future)))
    for stage, keys in (("pre", HOST + ACCOUNT), ("post", POST)):
        facts = [dict(key=k, source="host" if k in HOST else "account" if k in ACCOUNT
                      else "observer", ok=True) for k in keys]
        (d / (stage + ".json")).write_bytes(encode(dict(ids, until=future, facts=facts)))
    return d


def patch(d, name, **changes):
    path = d / (name + ".json")
    path.write_bytes(encode(dict(decode(path.read_bytes()), **changes)))


def records(d):
    return {f: (d / f).read_bytes() for f in RECORDS if (d / f).is_file()}


def reserve(d):
    obj = decode((d / "reserved.json").read_bytes())
    require(obj["attempt"] == decode((d / "permit.json").read_bytes())["attempt"] and obj["binding"] == digest(d / "candidate.json"),
            "reservation identity")
    for name in ("pre", "permit"):
        require(digest(d / (name + ".json")) in obj.values(), f"reservation lacks {name} digest")


def inspect(d, verb="inspect"):
    before = records(d)
    proc = subprocess.run([BINARY, verb, d], cwd=d, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=DEADLINE)
    require(records(d) == before, "inspection mutated records")
    require(b'"method"' not in proc.stdout, "unexpected wire output on inspection")
    return proc


def verify(d, assessment="qualified", *, changes=None, started=True,
           stale=False, explain=False, historical=False):
    findings = {k: "satisfied" for k in HOST + ACCOUNT}
    findings.update({k: "satisfied" if started else "unknown" for k in POST + ("protocol",)})
    findings.update(changes or {})
    expected = dict(assessment=assessment, authority="none", started=started, findings=findings)
    data = records(d)
    require(len(data) == 3, "missing durable record")
    report = decode(data["report.json"])
    require(data["commit"] == sha256(data["report.json"]).hexdigest().encode(), "bad commit")
    same({k: report[k] for k in expected}, expected, "report")
    require(report["attempt"] == decode((d / "permit.json").read_bytes())["attempt"], "wrong attempt")
    cutoff = report["cutoff"]
    require(type(cutoff) is int and 0 < cutoff <= int(time.time()), "invalid cutoff")
    if not historical:
        limits = []
        for stage, keys in [("pre", HOST + ACCOUNT)] + ([("post", POST)] if started else []):
            limit = decode((d / (stage + ".json")).read_bytes())["until"]
            limits.append(limit)
            for key in keys:
                require((findings[key] == "stale") == (cutoff >= limit), "expiry at cutoff")
        same(report["until"], min(limits), "report limit")
    if not historical:
        reserve(d)
        require(report["binding"] == digest(d / "candidate.json"), "wrong report binding")
        require(digest(d / "reserved.json") in report.values(), "report omits reservation")
        if started:
            require(digest(d / "post.json") in report.values(), "report omits post")
    view = inspect(d)
    require(view.returncode == 0 and len(view.stdout.splitlines()) == 1, "inspect exit or framing")
    actual = decode(view.stdout)
    expected["applicability"] = "stale" if stale else "current"
    same({k: actual[k] for k in expected}, expected, "inspection")
    if explain:
        text = inspect(d, "explain")
        require(text.returncode == 0, "explain exit")
        rendered = text.stdout.decode().lower()
        for word in (assessment, expected["applicability"], "none", *findings, *findings.values()):
            require(word in rendered, f"missing explanation: {word}")


def hold(d):
    view = inspect(d)
    if view.returncode == 0:
        state = decode(view.stdout)
        require(state.get("authority", "none") == "none", "hold asserted authority")
        require(state["assessment"] == "hold" and state.get("applicability") != "current",
                "incomplete record considered usable")
    else:
        require(0 < view.returncode < 126, "inspection crashed")


def wire(frame):
    return encode(frame) + b"\n"


def check_frame(line, expected):
    require(line.endswith(b"\n") and len(line) <= 16384, "invalid outgoing framing")
    # Decode strictly first, then strip only complete string tokens to check compactness.
    same(decode(line), expected, "outbound allowlist")
    outside = re.sub(rb'"(?:[^"\\]|\\.)*"', b'', line[:-1])
    require(not re.search(rb'\s', outside), "noncompact outbound frame")


def exhaust(pending, extra):
    require(not pending and not extra, "extra output or forbidden send")


class Peer:
    def __init__(self, d, command=None):
        self.start_time = int(time.time())
        self.deadline = time.monotonic() + DEADLINE
        self.process = subprocess.Popen(command or [BINARY, "run", d], cwd=d, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.pending = b""

    def left(self):
        return max(0, self.deadline - time.monotonic())

    def expect(self, frame, read_size=16384):
        while b"\n" not in self.pending:
            require(select.select([self.process.stdout], [], [], self.left())[0], "frame timeout")
            block = os.read(self.process.stdout.fileno(), read_size)
            require(block, "premature EOF")
            self.pending += block
            require(len(self.pending) <= 32768, "frame overflow")
        line, self.pending = self.pending.split(b"\n", 1)
        check_frame(line + b"\n", frame)

    def silent(self, interval=0.02):
        require(not self.pending, "premature buffered output")
        require(self.left() > interval, "silence deadline")
        require(not select.select([self.process.stdout], [], [], interval)[0],
                "premature queued output or EOF")

    def send(self, data):
        # Large identity controls can exceed Linux pipe capacity. Bound writes too.
        fd = self.process.stdin.fileno()
        os.set_blocking(fd, False)
        try:
            while data:
                require(self.left() and select.select([], [fd], [], self.left())[1], "write timeout")
                data = data[os.write(fd, data):]
        finally:
            os.set_blocking(fd, True)

    def release(self, hello=wire(HELLO)):
        self.silent()
        self.send(hello)
        self.expect(ACK)
        self.expect(START)

    def begin(self, d):
        self.expect(INIT)
        reserve(d)
        self.release()

    def finish(self, data=b"", success=True, killed=False):
        if killed:
            self.process.kill()
        extra, _ = self.process.communicate(data, timeout=self.left())
        exhaust(self.pending, extra)
        code = self.process.returncode
        expected = code == -signal.SIGKILL if killed else code == 0 if success else 0 < code < 126
        require(expected, f"unexpected exit {code}")


@contextmanager
def peer(d, command=None):
    reader = Peer(d, command)
    try:
        yield reader
    finally:
        p = reader.process
        if p.poll() is None:
            p.kill()
        p.wait(timeout=DEADLINE)
        p.stdin.close()
        p.stdout.close()


def refuse(d):
    before = records(d)
    with peer(d) as p:
        p.finish(success=False)
    require(records(d) == before, "refusal modified history")


def incomplete(d):
    reserve(d)
    require(not (d / "commit").exists(), "incomplete exchange was committed")
    hold(d)
    refuse(d)


def normal(d, *, payload=None, success=True, **expected):
    with peer(d) as p:
        p.begin(d)
        p.finish(wire(EVENT) + wire(RESULT) if payload is None else payload, success=success)
    if success:
        check_time(d, p.start_time)
        verify(d, **expected)
    else:
        incomplete(d)


def observation(d, key, value="contradicted"):
    stage = "post" if key in POST else "pre"
    facts = decode((d / (stage + ".json")).read_bytes())["facts"]
    if value == "unknown":
        facts = [fact for fact in facts if fact["key"] != key]
    else:
        next(fact for fact in facts if fact["key"] == key)["ok"] = False
    patch(d, stage, facts=facts)
    verdict = dict(assessment="rejected" if value == "contradicted" else "inconclusive",
                   changes={key: value})
    if stage == "post":
        normal(d, **verdict)
    else:
        no_start(d, **verdict)


def check_time(d, earliest):
    t = decode(records(d)["report.json"])["cutoff"]
    require(type(t) is int and earliest <= t <= int(time.time()), "cutoff outside run")


def no_start(d, **expected):
    with peer(d) as p:
        p.finish()
    check_time(d, p.start_time)
    verify(d, started=False, **expected)
    refuse(d)


def mismatch(d, properties, state="contradicted"):
    normal(d, payload=wire(EVENT) + wire(dict(RESULT, result=properties)),
           assessment="rejected" if state == "contradicted" else "inconclusive",
           changes={"protocol": state})


def detector_controls():
    check_frame(wire(START), START)
    for pending, extra in ((b"x", b""), (b"", b"\n")):
        try:
            exhaust(pending, extra)
        except AssertionError:
            continue
        raise AssertionError("trailing output missed")
    for method in ("turn/start", "account/read", "review/start"):
        # Mutate only the method in memory. Never put it on a pipe.
        try:
            check_frame(wire(dict(START, method=method)), START)
        except AssertionError:
            continue
        raise AssertionError("method substitution missed")


def check(case, d):
    def fresh(tag):
        return fixture(d.parent / tag)

    denied = dict(QH02="config", QH03="files", QH04="peers", QH05="channels",
                  QH06="binary", QH07="reaped", QH08="clean",
                  QA02="login", QA03="route", QA05="quota")
    if case in denied:
        observation(d, denied[case])
    elif case == "QH01":
        normal(d)
        wrong = fresh("wrong")
        patch(wrong, "pre", binding="0"*64)
        refuse(wrong)
    elif case == "QA01":
        normal(d, explain=True)
    elif case == "QA04":
        patch(d, "pre", until=1)
        no_start(d, assessment="inconclusive", stale=True,
                 changes={k: "stale" for k in HOST + ACCOUNT})
    elif case == "QA06":
        observation(d, "included", "unknown")
    elif case == "QA07":
        patch(d, "permit", expires=1)
        refuse(d)
        other = fresh("cancel")
        (other / "cancelled").touch()
        refuse(other)
    elif case == "QA08":
        # Keep first claimant blocked on its handshake as the other starts.
        with peer(d) as winner:
            winner.expect(INIT)
            reserve(d)
            before = records(d)
            with peer(d) as loser:
                winner.release()
                winner.finish(wire(EVENT) + wire(RESULT))
                loser.finish(success=False)
        verify(d)
        require(records(d)["reserved.json"] == before["reserved.json"], "reservation replaced")
    elif case == "QP01":
        normal(d, payload=wire(RESULT) + wire(EVENT))
    elif case == "QP02":
        props = dict(PROPERTIES)
        del props["isolatedDynamicTools"]
        mismatch(d, props, "unknown")
        mismatch(fresh("also-wrong"), dict(props, model="other"))
        normal(fresh("null"), payload=wire(EVENT) + wire(dict(
            RESULT, result=dict(PROPERTIES, isolatedDynamicTools=None))), success=False)
    elif case == "QP03":
        mismatch(d, dict(PROPERTIES, model="other"))
        mismatch(fresh("provider"), dict(PROPERTIES, modelProvider="other"))
    elif case == "QP04":
        mismatch(d, dict(PROPERTIES, instructionSources=["/mock/unexpected"]))
    elif case == "QP05":
        mismatch(d, dict(PROPERTIES, isolatedDynamicTools=False))
        mismatch(fresh("network"), dict(PROPERTIES, sandbox=dict(type="readOnly", networkAccess=True)))
        mismatch(fresh("tier"), dict(PROPERTIES, serviceTier="other"))
    elif case == "QP06":
        normal(d, payload=wire(EVENT)+wire(RESULT)+wire({"method": "hook/started"}), success=False)
        with peer(fresh("early")) as p:
            p.expect(INIT)
            p.finish(wire({"id": 80, "method": "approval/request"}) + wire(HELLO), success=False)
        incomplete(d.parent / "early")
    elif case == "QP07":
        with peer(d) as p:
            p.expect(INIT)
            p.finish(wire(dict(HELLO, result=dict(HELLO["result"], userAgent="codex/0"))),
                     success=False)
        incomplete(d)
    elif case == "QP08":
        props = dict(PROPERTIES)
        del props["serviceTier"]
        pair = wire(EVENT) + wire(RESULT)
        for index, payload in enumerate([
                wire(EVENT) + wire(dict(RESULT, result=props)),
                wire(RESULT), wire(EVENT) + pair, pair + b" ",
                pair.replace(b'"id":2', b'"id":2,"id":2'),
                pair.replace(b'"id":2', b'"id":3'), pair[:-1], pair + b"\xff",
                b" " * 16384 + pair,
                wire(EVENT) + wire(dict(RESULT, extra=False)),
                wire(EVENT) + wire(dict(RESULT, result=dict(PROPERTIES, thread=dict(THREAD, id="t2")))),
        ]):
            normal(fresh(f"invalid{index}"), payload=payload, success=False)
    elif case == "QL01":
        normal(d)
        refuse(d)
    elif case == "QL02":
        with peer(d) as p:
            p.expect(INIT)
            p.finish(wire({"id": 1, "error": {"code": 99}}), success=False)
        incomplete(d)
    elif case == "QL03":
        with peer(d) as p:
            p.expect(INIT)
            p.finish(killed=True)
        incomplete(d)
    elif case == "QL04":
        with peer(d) as p:
            p.begin(d)
            # Deliberately silent peer; test driver owns this shortened deadline.
            p.silent(0.1)
            p.finish(killed=True)
        incomplete(d)
    elif case == "QL05":
        normal(d)
        (d / "cancelled").touch()
        verify(d, stale=True)
        refuse(d)
        other = fresh("mid")
        with peer(other) as p:
            p.begin(other)
            (other / "cancelled").touch()
            p.finish(wire(EVENT) + wire(RESULT), success=False)
        incomplete(other)
    elif case == "QL06":
        detector_controls()
        normal(d)
    elif case == "QL07":
        (d / "post.json").unlink()
        normal(d, success=False)
        other = fresh("drain")
        with peer(other) as p:
            p.begin(other)
            p.process.stdin.write(wire(EVENT) + wire(RESULT))
            p.silent(0.1)
            p.finish(killed=True)
        incomplete(other)
    elif case == "QL08":
        normal(d)
        other = fresh("second")
        for file in ("permit", "pre", "post"):
            patch(other, file, attempt="p2")
        normal(other, payload=wire(RESULT)+wire(EVENT))
        refuse(other)
        verify(d)
    elif case == "QE01":
        observation(d, "files", "unknown")
    elif case == "QE02":
        facts = decode((d / "pre.json").read_bytes())["facts"]
        conflict = facts + [facts[0], dict(facts[0], ok=False)]
        patch(d, "pre", facts=conflict)
        no_start(d, assessment="inconclusive", changes={"files": "conflict"})
        other = fresh("deny")
        # Remove the positive config observation to leave an unambiguous negative.
        patch(other, "pre", facts=conflict[:1] + conflict[2:] + [dict(facts[1], ok=False)])
        no_start(other, assessment="rejected", changes={"files": "conflict", "config": "contradicted"})
    elif case == "QE03":
        facts = decode((d / "pre.json").read_bytes())["facts"]
        patch(d, "pre", facts=[dict(facts[0], source="account")] + facts[1:])
        no_start(d, assessment="inconclusive", changes={"files": "unknown"})
        other = fresh("wrong-denial")
        patch(other, "pre", facts=facts + [dict(facts[0], source="account", ok=False)])
        normal(other)
    elif case == "QE04":
        patch(d, "post", until=1)
        normal(d, assessment="inconclusive", stale=True, changes={k: "stale" for k in POST})
        for name in ("pre", "post"):
            other = fresh(name)
            normal(other)
            path = other / (name + ".json")
            path.write_bytes(path.read_bytes() + b"\n")
            verify(other, stale=True, historical=True)
    elif case == "QE05":
        normal(d)
        before = records(d)
        patch(d, "candidate", config="c2")
        verify(d, stale=True, historical=True)
        refuse(d)
        require(records(d) == before, "drift rewrote history")
    elif case == "QE06":
        (d / "label.txt").write_text("north")
        normal(d)
        (d / "label.txt").write_text("south")
        verify(d)
    elif case == "QE07":
        # Simulate lost acknowledgement by discarding return status, not SIGKILL.
        with peer(d) as p:
            p.begin(d)
            extra, _ = p.process.communicate(wire(EVENT) + wire(RESULT), timeout=p.left())
            exhaust(p.pending, extra)
        verify(d)
        refuse(d)
        (d / "commit").write_bytes(b"0"*64)
        hold(d)
        refuse(d)
    elif case == "QE08":
        normal(d, explain=True)
        info = decode(inspect(d).stdout)
        for bad in (dict(info, authority="dispatch"), dict(info, findings={})):
            try:
                same(bad, info, "mutant")
            except AssertionError:
                continue
            raise AssertionError("report mutation not detected")
    else:
        raise AssertionError(case)


CASES = [f"Q{g}{n:02}" for g in "HAPLE" for n in range(1, 9)]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("families", nargs="*")
    args = parser.parse_args()
    BINARY = args.binary.resolve(strict=True)
    selected = args.families or CASES
    if set(selected) - set(CASES):
        parser.error("unknown family")
    failed = 0
    for family in selected:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                check(family, fixture(Path(tmp) / "reader"))
        except Exception as exc:
            print(f"{family} FAIL {type(exc).__name__}: {exc}", flush=True)
            failed += 1
        else:
            print(f"{family} PASS", flush=True)
    print(f"{len(selected)-failed}/{len(selected)} passed")
    raise SystemExit(int(bool(failed)))
