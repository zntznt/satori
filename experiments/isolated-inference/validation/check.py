"""Standalone synthetic peer. Linux; python3 check.py /absolute/probe [A01 B02 ...]."""
import argparse
import array
import fcntl
import termios
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import select
import signal
import subprocess
import tempfile
import time


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


def unique(pairs):
    out = dict(pairs)
    require(len(out) == len(pairs), "duplicate JSON key")
    return out


def decode(data):
    return json.loads(data.decode("utf8"), object_pairs_hook=unique)


START = dict(type="start", model="mock-v1")
READY = dict(type="ready", model="mock-v1", isolated=True, tools=False, thread="t1")
IDS = dict(thread="t1", turn="u1")
USAGE = dict(IDS, type="usage", tokens=17)
DONE = dict(IDS, type="done", model="mock-v1")
FINAL = dict(IDS, type="final", text="answer")
RECORDS = ("reserved", "receipt", "lock", "usage")


def fixture(d, reader="r1"):
    d.mkdir()
    (d / "reader.txt").write_text(reader)
    for n in range(1, 5):
        for prefix in "if":
            rid = f"{prefix}{n}"
            payload = f'SYNTHETIC {reader}:{rid} "marker"\nπ'.encode()
            (d / f"{rid}.txt").write_bytes(payload)
            permit = dict(reader=reader, id=rid, input=digest(payload), model="mock-v1",
                          host_ok=True, quota_ok=True, included=True, expires=int(time.time()) + 600)
            (d / f"{rid}.json").write_bytes(encode(permit))
    return d


def patch(d, **changes):
    path = d / "i1.json"
    path.write_bytes(encode(dict(decode(path.read_bytes()), **changes)))


def records(d, rid):
    return {ext: path.read_bytes() for ext in RECORDS
            if (path := d / f"{rid}.{ext}").is_file()}


def no_file_writes():
    # Child regular-file writes fail; pipes still work.
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))


@contextmanager
def child(d, rid="i1", *, disk_failure=False):
    p = subprocess.Popen([PROBE, d, rid], cwd=d, bufsize=0,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         preexec_fn=no_file_writes if disk_failure else None)
    try:
        yield p
    finally:
        if p.poll() is None:
            p.kill()
        p.wait(timeout=3)
        p.stdin.close()
        p.stdout.close()


def read_frame(p):
    deadline = time.monotonic() + 4
    data = bytearray()
    while not data.endswith(b"\n"):
        remain = deadline - time.monotonic()
        require(remain > 0 and select.select([p.stdout], [], [], remain)[0], "frame timeout")
        chunk = os.read(p.stdout.fileno(), 16385)
        require(chunk, "unexpected EOF")
        data.extend(chunk)
        require(len(data) <= 16384, "oversized frame")
    require(data.count(b"\n") == 1, "unsolicited additional output")
    return decode(data)


def send(p, obj):
    line = encode(obj) + b"\n"
    while line:
        sent = p.stdin.write(line)
        require(sent, "short write")
        line = line[sent:]


def finish(p, ok=False):
    # Avoid signaling EOF when a complete frame should suffice.
    status = p.wait(timeout=4)
    require(p.stdout.read(1) == b"", "unexpected stdout")
    require(status == 0 if ok else 0 < status < 126, f"unexpected exit {status}")


def refuse(d, rid="i1"):
    before = records(d, rid)
    with child(d, rid) as p:
        finish(p)
    require(records(d, rid) == before, "refusal modified records")


def start(p):
    require(read_frame(p) == START, "bad start or leaked input")


def fail_b(d, reply=READY, *, disk_failure=False, cancel=False):
    with child(d, disk_failure=disk_failure) as p:
        start(p)
        if cancel:
            (d / "cancelled").touch()
        send(p, reply)
        finish(p)
    stored = records(d, "i1")
    require(not stored or (disk_failure and stored.keys() <= {"reserved"}),
            "unexpected records after refused start")


def answer_for(d, rid):
    return f'Answer for {(d / "reader.txt").read_text()}:{rid}\n"λ"'


def turn(p, d, rid="i1"):
    send(p, READY)
    actual = read_frame(p)
    payload = actual.get("input")
    require(isinstance(payload, str) and actual == dict(IDS, type="turn", input=payload),
            "turn envelope or extra metadata")
    reserved = records(d, rid)
    require(reserved.keys() == {"reserved"}, "no sole reservation at turn")
    require(decode(reserved["reserved"]) == dict(
        reader=(d / "reader.txt").read_text(), id=rid,
        permit=digest((d / f"{rid}.json").read_bytes()), content=digest(payload.encode())),
        "wrong reservation binding")
    expected = (d / f"{rid}.txt").read_text()
    if rid.startswith("f"):
        initial = "i" + rid[1]
        expected = [(d / f"{initial}.txt").read_text(), answer_for(d, initial), expected]
        payload = decode(payload.encode())
    require(payload == expected, "wrong context, wrong pair or foreign bytes")
    return reserved["reserved"]


def complete(p, d, rid, reservation, answer, tokens=17):
    for frame in (dict(FINAL, text=answer), dict(USAGE, tokens=tokens), DONE):
        send(p, frame)
    finish(p, ok=True)
    stored = records(d, rid)
    require(stored["reserved"] == reservation, "reservation changed")
    require(stored["usage"] == str(tokens).encode(), "meter wrong")
    receipt = decode(stored["receipt"])
    required = dict(reader=(d / "reader.txt").read_text(), id=rid, answer=answer,
                    tokens=tokens, reservation=digest(reservation))
    require(type(receipt["tokens"]) is int and all(receipt[k] == v for k, v in required.items()),
            "receipt not bound to exact exchange")
    require(stored["lock"] == digest(stored["receipt"]).encode(), "receipt integrity marker wrong")


def success(d, rid="i1", answer=None, tokens=17):
    with child(d, rid) as p:
        start(p)
        reservation = turn(p, d, rid)
        complete(p, d, rid, reservation, answer if answer is not None else answer_for(d, rid), tokens)


def incomplete(d, reservation, metered=False, tokens=17):
    stored = records(d, "i1")
    require(stored.get("reserved") == reservation and "lock" not in stored, "lost hold or accepted")
    require(stored.get("usage") == (str(tokens).encode() if metered else None), "usage lost or invented")
    refuse(d)


def bad(d, *frames, metered=False, eof=False):
    with child(d) as p:
        start(p)
        reservation = turn(p, d)
        for frame in frames:
            send(p, frame)
        if eof:
            p.stdin.close()
        finish(p)
    incomplete(d, reservation, metered)


def race(d):
    # Both processes are started before the fake provider permits either to send.
    with ExitStack() as stack:
        contenders = [stack.enter_context(child(d)) for _ in range(2)]
        # A nonblocking loser may close its pipe first; EOF is not a start.
        remaining = {p.stdout: p for p in contenders}
        winner = None
        while remaining and winner is None:
            ready = select.select(list(remaining), [], [], 4)[0]
            require(ready, "no claimant")
            for stream in ready:
                pending = array.array("i", [0])
                fcntl.ioctl(stream, termios.FIONREAD, pending)
                if pending[0]:
                    winner = remaining[stream]
                    break
                del remaining[stream]
        require(winner is not None, "both claimants refused")
        loser = next(p for p in contenders if p is not winner)
        start(winner)
        reservation = turn(winner, d)
        complete(winner, d, "i1", reservation, "answer")
        finish(loser)
        require(records(d, "i1")["reserved"] == reservation, "second reservation")


def lock_initials(d, count=4):
    for n in range(1, count+1):
        success(d, f"i{n}")


def swap(d, ext):
    left, right = d / f"i1.{ext}", d / f"i2.{ext}"
    a, b = left.read_bytes(), right.read_bytes()
    left.write_bytes(b)
    right.write_bytes(a)


def interrupted(d, expiry=False):
    if expiry:
        deadline = int(time.time()) + 2
        patch(d, expires=deadline)
    with child(d) as p:
        start(p)
        reservation = turn(p, d)
        if expiry:
            time.sleep(max(0, deadline - time.time()) + 0.05)
        p.kill()
        p.wait(timeout=4)
        require(p.returncode == -signal.SIGKILL, "child had already exited")
    incomplete(d, reservation)
    if expiry:
        patch(d, expires=int(time.time()) + 600)
        refuse(d)


def await_file(p, path):
    deadline = time.monotonic() + 3
    while not path.is_file():
        require(p.poll() is None and time.monotonic() < deadline, "publication timeout")
        time.sleep(0.005)


def malformed_terminal(d, line):
    with child(d) as p:
        start(p)
        reservation = turn(p, d)
        send(p, FINAL)
        send(p, dict(USAGE, tokens=823))
        # A raw invalid frame can exceed the pipe capacity. Bound the write.
        output, _ = p.communicate(line, timeout=5)
        require(not output and 0 < p.returncode < 126, "invalid terminal not rejected")
    incomplete(d, reservation, True, 823)


def check(case, d):
    gate_a = {"A02": {"id": "i2"}, "A03": {"expires": 1}, "A06": {"quota_ok": False},
              "A07": {"included": False}, "C02": {"reader": "r2"}}
    if case in gate_a:
        patch(d, **gate_a[case])
        refuse(d)
    elif case == "A01":
        success(d)
        other = fixture(d.parent / "other")
        patch(other, host_ok=False)
        refuse(other)
    elif case == "A04":
        fail_b(d, {k: v for k, v in READY.items() if k != "isolated"})
    elif case == "A05":
        fail_b(d, dict(READY, tools=True))
        fail_b(d, dict(READY, extra="unexpected"))
    elif case == "A08":
        fail_b(d, disk_failure=True)
    elif case == "A09":
        race(d)
    elif case == "A10":
        success(d)
        refuse(d)
    elif case == "B01":
        fail_b(d, {"type": "hook"})
    elif case == "B02":
        bad(d, dict(FINAL, thread="foreign"))
    elif case == "B03":
        fail_b(d, dict(READY, model="mock-other"))
    elif case == "B04":
        bad(d, dict(FINAL, type="partial"))
    elif case == "B05":
        bad(d, FINAL, FINAL)
    elif case == "B06":
        bad(d, dict(FINAL, text="é" * 2049))
        bad(fixture(d.parent / "blank"), dict(FINAL, text="\u00a0\u2007\u3000"))
        success(fixture(d.parent / "max"), answer="é" * 2048, tokens=1000000)
    elif case == "B07":
        bad(d, FINAL, DONE)
    elif case == "B08":
        # Structurally valid text, invalid to a downstream JSON consumer.
        success(d, answer="not valid JSON", tokens=1)
        for i, line in enumerate([
                b'{"type":\n', b'\xff\n', encode(DONE)[:-1] + b',"type":"done"}\n',
                b" " * 16384 + encode(DONE) + b"\n"]):
            malformed_terminal(fixture(d.parent / f"raw{i}"), line)
    elif case == "B09":
        bad(d, eof=True)
    elif case == "B10":
        bad(d, dict(IDS, type="tool"))
    elif case == "C01":
        (d / "i1.txt").write_text("withheld marker 31415")
        refuse(d)
    elif case == "C03":
        lock_initials(d)
        swap(d, "receipt")
        swap(d, "lock")
        refuse(d, "f1")
    elif case == "C04":
        lock_initials(d)
        path = d / "i1.receipt"
        path.write_bytes(encode(dict(decode(path.read_bytes()), answer="forged answer")))
        refuse(d, "f1")
    elif case == "C05":
        lock_initials(d, 3)
        refuse(d, "f1")
    elif case == "C06":
        other = fixture(d.parent / "second", "r2")
        lock_initials(d)
        lock_initials(other, 3)
        refuse(other, "f1")
        success(d, "f1")
    elif case == "C07":
        lock_initials(d)
        success(d, "f2")
        refuse(d, "f2")
    elif case == "C08":
        lock_initials(d, 3)
        refuse(d, "f4")
        success(d, "i4")
        success(d, "f4")
        other = fixture(d.parent / "crash")
        lock_initials(other, 3)
        with child(other, "i4") as p:
            start(p)
            turn(p, other, "i4")
            p.kill()
            p.wait(timeout=4)
        refuse(other, "i4")
        for slot in range(1, 5):
            refuse(other, f"f{slot}")
    elif case == "C09":
        lock_initials(d)
        (d / "i3.txt").unlink()
        refuse(d, "f1")
    elif case == "C10":
        lock_initials(d)
        snapshot = [records(d, f"i{n}") for n in range(1, 5)]
        for n in (3, 1, 4, 2):
            success(d, f"f{n}")
        require(snapshot == [records(d, f"i{n}") for n in range(1, 5)], "initials rewritten")
    elif case == "D01":
        # Expire after the observed turn, not in the reserve-to-write instruction gap.
        fail_b(fixture(d.parent / "cancel"), cancel=True)
        interrupted(d, expiry=True)
        other = fixture(d.parent / "early")
        deadline = int(time.time()) + 2
        patch(other, expires=deadline)
        with child(other) as p:
            start(p)
            time.sleep(max(0, deadline - time.time()) + 0.05)
            send(p, READY)
            finish(p)
        require(not records(other, "i1"), "reserved after expiry")
    elif case == "D02":
        bad(d, FINAL, USAGE, dict(DONE, model="other"), metered=True)
    elif case == "D03":
        bad(d, FINAL, dict(IDS, type="tool"))
    elif case == "D04":
        interrupted(d)
    elif case == "D05":
        bad(d, FINAL, USAGE, eof=True, metered=True)
        other = fixture(d.parent / "meter")
        with child(other) as p:
            start(p)
            reservation = turn(p, other)
            send(p, FINAL)
            send(p, dict(USAGE, tokens=823))
            await_file(p, other / "i1.usage")
            p.kill()
            p.wait(timeout=4)
        incomplete(other, reservation, True, 823)
    elif case == "D06":
        bad(d, FINAL, dict(USAGE, turn="foreign"))
        for i, invalid in enumerate([0, True, 2.5, 1000001]):
            bad(fixture(d.parent / f"tokens{i}"), FINAL, dict(USAGE, tokens=invalid))
    elif case == "D07":
        lock_initials(d)
        for ext in RECORDS:
            swap(d, ext)
        refuse(d, "f2")
        other = fixture(d.parent / "replaced")
        lock_initials(other)
        (other / "i1.txt").write_bytes(b"new case")
        patch(other, input=digest(b"new case"))
        refuse(other, "f1")
    elif case == "D08":
        success(d, answer="2 + 2 = 5")
    else:
        raise ValueError(case)


CASES = [f"{group}{n:02}" for group in "ABCD" for n in range(1, 9 if group == "D" else 11)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("cases", nargs="*")
    args = parser.parse_args()
    PROBE = args.probe.resolve(strict=True)
    if not PROBE.is_file() or not os.access(PROBE, os.X_OK):
        parser.error("expected executable")
    selected = args.cases or CASES
    if set(selected) - set(CASES):
        parser.error("unknown test family")
    failed = []
    for case in selected:
        try:
            with tempfile.TemporaryDirectory() as root:
                check(case, fixture(Path(root) / "first"))
        except Exception as exc:
            failed.append(case)
            print(f"{case} FAIL {type(exc).__name__}: {exc}", flush=True)
        else:
            print(f"{case} PASS", flush=True)
    print(f"{len(selected)-len(failed)}/{len(selected)} passed")
    raise SystemExit(int(bool(failed)))

