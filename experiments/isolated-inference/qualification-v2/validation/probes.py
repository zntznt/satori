"""Separate synthetic v2 controls. Usage: python3 -B validation/probes.py /abs/v2 /abs/v1"""
import argparse
from pathlib import Path
import select
import sys
import tempfile
import time

import check as c
from check import require, wire

hello, event, result = map(wire, (c.HELLO, c.EVENT, c.RESULT))
pair = event + result


def queued(d, split):
    # One atomic pipe write, confirmed complete with FIONREAD before any read.
    # Keep stdout open so EOF cannot trigger a false detection.
    sender = """import os,sys
data = bytes.fromhex(sys.argv[1])
if os.write(1, data) != len(data): sys.exit(2)
sys.stdin.buffer.read()
"""
    first = wire(c.INIT)
    transcript = first + wire(c.ACK) + wire(c.START)
    # FIONREAD synchronizes without consuming bytes; there is only one writer.
    import array
    import fcntl
    import termios
    with c.peer(d, [sys.executable, "-I", "-c", sender, transcript.hex()]) as p:
        require(select.select([p.process.stdout], [], [], p.left())[0], "sender stalled")
        count = array.array("i", [0])
        fcntl.ioctl(p.process.stdout, termios.FIONREAD, count)
        require(count[0] == len(transcript), "transcript not already queued")
        p.expect(c.INIT, len(first) if split else 16384)
        require(p.pending == (b"" if split else transcript[len(first):]), "wrong read boundary")
        try:
            p.release()
        except AssertionError as exc:
            expected = "premature queued output or EOF" if split else "premature buffered output"
            require(str(exc) == expected and p.process.poll() is None, "wrong rejection cause")
        else:
            raise AssertionError("early sends accepted")
        p.expect(c.ACK)
        p.expect(c.START)
        p.finish()


def outbound(d):
    for bad in (b" " + hello, hello[:-1] + b"\r\n", hello.replace(b":", b":\t"),
                hello.replace(b'"id":1', b'"id":true'), hello.replace(b'"id":1', b'"id":1.0'),
                hello.replace(b'"id":1', b'"id":1,"\\u0069d":1')):
        try:
            c.check_frame(bad, c.HELLO)
        except AssertionError:
            continue
        raise AssertionError("invalid outbound accepted")
    c.check_frame(wire(c.START), c.START)


def identity(d, response=hello, success=True):
    with c.peer(d) as p:
        p.expect(c.INIT)
        c.reserve(d)
        p.silent(0.1)
        if success:
            p.release(response)
            p.finish(pair)
        else:
            p.finish(response, success=False)
    if success:
        c.check_time(d, p.start_time)
        c.verify(d)
    else:
        c.incomplete(d)


def limit_wait(p, limit):
    remaining = limit - time.time()
    require(0 < remaining < p.left() - 0.3, "missed timing window")
    p.silent(remaining + 0.03)
    require(int(time.time()) >= limit, "expiry not reached")


def interrupt(d, action):
    limit = int(time.time()) + 2
    if action == "permit":
        c.patch(d, "permit", expires=limit)
    elif action == "pre":
        c.patch(d, "pre", until=limit)
    with c.peer(d) as p:
        p.expect(c.INIT)
        c.reserve(d)
        p.silent()
        if action == "cancel":
            (d / "cancelled").touch()
            p.silent()
        else:
            limit_wait(p, limit)
        p.finish(hello, success=False)
    c.incomplete(d)


def stalled(d):
    with c.peer(d) as p:
        p.begin(d)
        p.send(event + result[:-1])  # LF and EOF withheld
        p.deadline = min(p.deadline, time.monotonic() + 0.25)
        require(not p.pending and not select.select([p.process.stdout], [], [], p.left())[0],
                "voluntary EOF or unexpected send during stall")
        require(time.monotonic() >= p.deadline and p.process.poll() is None, "not a timeout")
        p.process.kill()
        extra, _ = p.process.communicate(timeout=1)
        c.exhaust(p.pending, extra)
        require(p.process.returncode == -c.signal.SIGKILL, "not externally terminated")
    c.incomplete(d)


def expired_exchange(d):
    limit = int(time.time()) + 2
    c.patch(d, "pre", until=limit)
    with c.peer(d) as p:
        p.begin(d)
        limit_wait(p, limit)
        p.finish(pair)
    c.check_time(d, limit)
    c.verify(d, "inconclusive", changes={k: "stale" for k in c.HOST + c.ACCOUNT},
             stale=True, explain=True)
    c.refuse(d)


def history(d, permit_only):
    limit = int(time.time()) + 2
    if permit_only:
        c.patch(d, "permit", expires=limit)
    else:
        c.patch(d, "post", until=limit)
    c.normal(d)
    snapshot = c.records(d)
    remaining = limit - time.time()
    require(0 < remaining < 3, "missed history window")
    time.sleep(remaining + 0.03)
    require(int(time.time()) >= limit, "history not expired")
    c.verify(d, stale=not permit_only, explain=True)
    c.refuse(d)
    require(c.records(d) == snapshot, "history changed")


def old_history(d):
    with c.peer(d, [V1, "run", d]) as p:
        p.begin(d)
        p.finish(pair)
    data = c.records(d)
    require("cutoff" not in c.decode(data["report.json"]), "not a v1 fixture")
    require(data["commit"] == c.sha256(data["report.json"]).hexdigest().encode(), "bad v1 history")
    failed = []
    for verb in ("inspect", "explain"):
        proc = c.inspect(d, verb)
        if not (0 < proc.returncode < 126 and b"current" not in proc.stdout.lower()):
            failed.append(verb)
    c.refuse(d)
    require(not failed, f"v1 history not refused by {failed}")


def lone(d, filename):
    (d / filename).write_bytes(b"spent")
    c.refuse(d)
    c.hold(d)


def size(frame, n):
    return frame[:-1] + b" " * (n - len(frame)) + b"\n"


def tests():
    yield "outbound controls", outbound
    yield "early coalesced", queued, False
    yield "early split", queued, True
    yield "withhold then release", identity
    yield "wrong identity", identity, hello.replace(b"linux", b"other"), False
    yield "identity spaces tabs", identity, b' \t' + hello[:-1].replace(b':', b' \t: ') + b'\t \n'
    yield "identity 16384", identity, size(hello, 16384)
    yield "identity 16385", identity, size(hello, 16385), False
    yield "identity CR", identity, b"\r" + hello, False
    spaced = b"\t " + result[:-1].replace(b",", b" \t,\t ").replace(b":", b" :\t") + b" \t\n"
    for label, payload in [
            ("spaced reverse", spaced + event),
            ("result 16384", event + size(result, 16384)),
            ("escaped string", pair.replace(b"mock-v1", b"mock-\\u00761"))]:
        yield label, exchange, payload, True
    for label, payload in [
            ("result 16385", event + size(result, 16385)),
            ("CRLF", event + result[:-1] + b"\r\n"),
            ("raw CR", event + result.replace(b":", b":\r", 1)),
            ("BOM", event + b"\xef\xbb\xbf" + result),
            ("embedded LF", event + result.replace(b":", b":\n", 1)),
            ("blank", event + b"\n" + result),
            ("nested escaped duplicate", pair.replace(b'"networkAccess":false',
                                                      b'"networkAccess":false,"network\\u0041ccess":false')),
            ("float id", pair.replace(b'"id":2', b'"id":2.0')),
            ("numeric boolean", pair.replace(b'"ephemeral":true', b'"ephemeral":1')),
            ("invalid UTF8", pair.replace(b"mock-v1", b"\xff")),
            ("trailing", pair + b"\t")]:
        yield label, exchange, payload, False
    yield "partial timeout SIGKILL", stalled
    for action in ("cancel", "permit", "pre"):
        yield "withhold " + action, interrupt, action
    yield "expired during exchange", expired_exchange
    yield "stale history", history, False
    yield "permit alone", history, True
    yield "v1 history", old_history
    for filename in c.RECORDS:
        yield "replay " + filename, lone, filename


def exchange(d, payload, success):
    c.normal(d, payload=payload, success=success)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("v1", type=Path)
    args = parser.parse_args()
    c.BINARY = args.binary.resolve(strict=True)
    V1 = args.v1.resolve(strict=True)
    cases = list(tests())
    failed = 0
    for label, test, *params in cases:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                test(c.fixture(Path(tmp) / "reader"), *params)
        except Exception as exc:
            print(f"{label} FAIL {type(exc).__name__}: {exc}", flush=True)
            failed += 1
        else:
            print(f"{label} PASS", flush=True)
    print(f"{len(cases)-failed}/{len(cases)} probes passed")
    raise SystemExit(int(bool(failed)))
