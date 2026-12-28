"""Bloodwork 03. Run on Linux with python3 check.py. No live workers."""
from contextlib import contextmanager
from itertools import combinations
import fcntl
import os
from pathlib import Path
from select import select
from statistics import median
import subprocess as sp
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parent
HEADER = "objective export v1 attempts=1\n"
ACTIONS = ("claim", "receipt", "accept")
RESULTS = ("grant", "review", "closed")
STATES = ("open", "pending A", "review A", "closed A")
BUILDS = {
    "python": [],
    "go": ["go", "build", "-p=1", "-o", "ledger-go", "ledger.go"],
    "rust": ["rustc", "--edition=2021", "-O", "ledger.rs", "-o", "ledger-rust"],
    "blood": ["blood", "build", "--release", "-o", "../ledger-blood"],
}


def history(n, who="A"):
    return HEADER + "".join(f"{a} {who}\n" for a in ACTIONS[:n])


def command(name, action, who, gate="-"):
    base = [sys.executable, ROOT / "ledger.py"] if name == "python" else [ROOT / f"ledger-{name}"]
    return [*base, action, who, gate]


def expect(root, name, action, result, who="A"):
    out = sp.check_output(command(name, action, who), cwd=root, timeout=5)
    assert out == (result + "\n").encode(), (name, action, who, result, out)


@contextmanager
def paused(root, name, action, who, gate):
    with sp.Popen(command(name, action, who, gate), cwd=root,
                  stdin=sp.PIPE, stdout=sp.PIPE) as child:
        try:
            assert select([child.stdout], [], [], 5)[0], (name, gate, "timeout")
            assert child.stdout.readline() == b"ready\n", (name, action, gate)
            yield child
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def race(left, right):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"
        path.write_text(HEADER)
        with paused(tmp, left, "claim", "A", "start") as a, \
                paused(tmp, right, "claim", "B", "start") as b:
            for child in (a, b):
                child.stdin.write(b"x")
                child.stdin.flush()
            results = [p.communicate(timeout=5)[0] for p in (a, b)]
            assert a.returncode == b.returncode == 0
        assert sorted(results) == [b"denied\n", b"grant\n"], (left, right, results)
        winner = "AB"[results.index(b"grant\n")]
        assert path.read_text() == history(1, winner)
        expect(tmp, right, "claim", "replay", winner)
        expect(tmp, left, "receipt", "review", winner)
        expect(tmp, right, "accept", "closed", winner)
        assert path.read_text() == history(3, winner)


def replay(name):
    # Model every valid historical prefix, including late and conflicting events.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"
        for n, state in enumerate(STATES):
            path.write_text(history(n))
            expect(tmp, name, "status", state)
            for i, action in enumerate(ACTIONS):
                for who in "AB":
                    path.write_text(history(n))
                    result = "denied"
                    if not n or who == "A":
                        if i < n:
                            result = "replay"
                        elif i == n:
                            result = RESULTS[i]
                    expect(tmp, name, action, result, who)
                    expected = history(n + 1, who) if result in RESULTS else history(n)
                    assert path.read_text() == expected
        for bad in ("", HEADER[:-1], history(1) + "receipt B\n", history(2)[:-1],
                    history(1) + "claim A\n", HEADER + "accept A\n"):
            path.write_text(bad)
            expect(tmp, name, "claim", "corrupt")
            assert path.read_text() == bad


def crash(name, i, gate):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"
        sink = Path(tmp) / "exports"
        path.write_text(history(i))
        if i:
            sink.write_text("A\n")  # effect happened before reporting
        action = ACTIONS[i]
        committed = gate == "committed"
        with paused(tmp, name, action, "A", gate) as child:
            # Probe the exact inode, not just same-language exclusion.
            with (Path(tmp) / "lock").open("r+") as peer:
                try:
                    fcntl.flock(peer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    pass
                else:
                    raise AssertionError((name, gate, "shared lock not held"))
            staged = Path(tmp) / "new"
            if committed:
                assert not staged.exists()
            else:
                expected = history(i) + action if gate == "partial" else history(i + 1)
                assert staged.read_text() == expected
            child.kill()
            assert child.wait(timeout=5) == -9
        n = i + committed
        assert path.read_text() == history(n)
        expect(tmp, name, "status", STATES[n])
        if n:
            expect(tmp, name, "claim", "denied", "B")
        if i:
            assert sink.read_text() == "A\n"
            expect(tmp, name, "claim", "replay")
        expect(tmp, name, action, "replay" if committed else RESULTS[i])
        assert path.read_text() == history(i + 1)
        if not i and committed:
            # Lost grant: pending, but no independent proof of execution.
            assert not sink.exists()
            expect(tmp, name, "status", "pending A")
            return
        if not i:
            sink.write_text("A\n")  # only after an acknowledged new grant
        assert sink.read_text() == "A\n"
        expect(tmp, name, "claim", "replay")
        if not i:
            expect(tmp, name, "receipt", "review")
        expect(tmp, name, "accept", "replay" if i == 2 else "closed")
        assert path.read_text() == history(3) and sink.read_text() == "A\n"


def measure(name):
    times, peaks = [], []
    for _ in range(7):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events"
            path.write_text(HEADER)
            start = perf_counter()
            expect(tmp, name, "claim", "grant")
            times.append(1000 * (perf_counter() - start))
            path.write_text(HEADER)
            with paused(tmp, name, "claim", "A", "committed") as p:
                status = Path(f"/proc/{p.pid}/status").read_text()
                peaks.append(int(status.split("VmHWM:")[1].split()[0]))
                assert p.communicate(b"x", timeout=5)[0] == b"grant\n" and p.returncode == 0
    return median(times), median(peaks)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions must be enabled")
    os.environ.update(GOMAXPROCS="1", GOPROXY="off", GOTOOLCHAIN="local")
    for name, build in BUILDS.items():
        start = perf_counter()
        if build:
            sp.run(build, cwd=ROOT / "blood" if name == "blood" else ROOT, check=True, timeout=50)
        elapsed = perf_counter() - start
        replay(name)
        for i in range(3):
            for gate in ("partial", "prepared", "committed"):
                crash(name, i, gate)
        for _ in range(8):
            race(name, name)
        ms, kib = measure(name)
        print(f"{name}: PASS build={elapsed:.3f}s claim={ms:.2f}ms HWM={kib}KiB", flush=True)
    for pair in combinations(BUILDS, 2):
        race(*pair)
    print("PASS 6 mixed races")
