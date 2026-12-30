"""P3 single-writer collection. Requires independent build and freeze approval."""
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
P2 = HERE.parent / "useful-progress"
sys.path.insert(0, str(P2))
import audit
import fixtures
from audit import digest, read, require
from observer import Trace, inventory

ENV = dict(LC_ALL="C", TZ="UTC", PATH="/usr/bin:/bin")


def plain(path):
    require(path.is_absolute() and path.resolve(strict=True) == path, f"unsafe path: {path}")
    return path.stat()


def private(path):
    st = plain(path)
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() and not st.st_mode & 0o077,
            f"need private directory: {path}")


def sha(path):
    st = plain(path)
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, f"unsafe file: {path}")
    return digest(path.read_bytes())


def sync(directory):
    fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save(path, data):
    raw = (json.dumps(data, sort_keys=True, allow_nan=False) + "\n").encode()
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    sync(path.parent)
    require(sha(path) == digest(raw), "write mismatch")
    return digest(raw)


def state(trial):
    plain(trial)
    require({p.name for p in trial.iterdir()} == {"packet", "run"}, f"trial layout {trial}")
    return {part: {f: digest(b) for f, b in fixtures.read_files(trial / part).items()}
            for part in ("packet", "run")}


def describe(batch):
    manifest = batch / "manifest.json"
    manifest_sha = sha(manifest)
    m = read(manifest)
    trials = m["trials"]
    require({p.name for p in batch.iterdir()} ==
            set(trials) | {"manifest.json", "checks.json", "records"}, "batch layout")
    binaries = m["binaries"]
    require(set(binaries) == {"original", "checkpoint"} and
            binaries["original"]["sha256"] != binaries["checkpoint"]["sha256"], "builds")
    for build in binaries.values():
        path = Path(build["path"])
        require(batch not in path.parents and sha(path) == build["sha256"]
                and os.access(path, os.X_OK), "invalid build")
    records = batch / "records"
    plain(records)
    require({p.name for p in records.iterdir()} == set(trials), "record roster")
    construction = {"checks.json": sha(batch / "checks.json")}
    ready, schedule = {}, []
    cli = binaries["original"]["path"]
    audit.check(batch)
    for uid, spec in sorted(trials.items()):
        trial = batch / uid
        folder = records / uid
        plain(folder)
        expected = {"before.json", "ready.json"}
        if spec["case"] != "P2-06":
            expected.update(["request.json", "exit.json", "exited.json", "stdout", "stderr"])
        if spec["case"].startswith("P2-05"):
            expected.update(["boundary.json", "checkpoint.json"])
        require({p.name for p in folder.iterdir()} == expected, f"records {uid}")
        for p in folder.iterdir():
            construction[str(p.relative_to(batch))] = sha(p)
        ready[uid] = state(trial)
        saved = read(folder / "ready.json")
        require(all(saved[k] == v for k, v in ready[uid].items()), f"ready {uid}")
        run = str(trial / "run")
        cwd = str(trial / "packet")
        control = spec["case"] == "P2-06"
        if not control:
            schedule.append(dict(uid=uid, label="advice", cwd=cwd,
                                 argv=[cli, "handoff", "--run", run]))
        schedule.append(dict(uid=uid, label="request", cwd=cwd,
                             argv=[cli, "step", "--run", run, "initial" if control else "successor"]))
    require(fixtures.compare_pairs(batch, trials) == read(batch / "checks.json")["pair_deltas"],
            "construction checks")
    sources = [HERE / "collector.py", HERE / "protocol.md", P2 / "observer.py",
               P2 / "audit.py", P2 / "fixtures.py", P2 / "contract.md"]
    return dict(batch=str(batch), manifest_sha256=manifest_sha, construction=construction,
                binaries=binaries, sources={str(p): sha(p) for p in sources},
                expires_unix=m["expires_unix"], ready=ready, schedule=schedule,
                settings=dict(timeout_s=5, start_margin_s=300, launch_margin_s=60,
                              stdin="null", env=ENV, HOME="fresh private empty per invoke"))


def guard(batch, freeze, output=None):
    os.umask(0o077)
    private(batch)
    private(batch.parent)
    claim = batch.with_name(batch.name + ".p3-claim.json")
    close = batch.with_name(batch.name + ".p3-close.json")
    paths = [freeze, claim, close] + ([output] if output else [])
    require(len(set(paths)) == len(paths), "reserved path")
    for path in paths:
        private(path.parent)
        require(batch not in path.parents and path != batch, "external paths required")
        if path != freeze:
            require(not os.path.lexists(path), f"already exists: {path}")
    return claim, close


def prepare(batch, freeze):
    guard(batch, freeze)
    print(save(freeze, describe(batch)))


def verify(batch, frozen, expected):
    require(sha(batch / "manifest.json") == frozen["manifest_sha256"], "manifest drift")
    for name, pin in frozen["construction"].items():
        require(sha(batch / name) == pin, f"construction drift {name}")
    for uid, pins in expected.items():
        require(state(batch / uid) == pins, f"endpoint drift {uid}")
    cli = frozen["binaries"]["original"]
    require(sha(Path(cli["path"])) == cli["sha256"], "CLI drift")


def perform(batch, output, frozen, seals):
    expected = frozen["ready"].copy()
    end = frozen["expires_unix"]
    require(end - time.time() >= 300, "start margin")
    from itertools import groupby
    for uid, calls in groupby(frozen["schedule"], key=lambda c: c["uid"]):
        trial = batch / uid
        log = output / (uid + ".jsonl")
        with Trace(trial, log) as trace:
            sync(output)
            for i, call in enumerate(calls):
                with TemporaryDirectory(dir=output) as home:
                    os.environ.clear()
                    os.environ.update(ENV, HOME=home)
                    verify(batch, frozen, expected)
                    require(sha(log) == seals.get(log.name, digest(b"")), "trace drift")
                    require(end - time.time() >= 60, "launch margin")
                    trace.invoke(call["label"], call["argv"], timeout=5)
                seals[log.name] = sha(log)
                rows = [json.loads(line) for line in log.read_bytes().splitlines()]
                require([r["seq"] for r in rows] == list(range(1, 4*(i+1)+1)) and
                        [r["kind"] for r in rows] == ["snapshot","submission","capture","snapshot"]*(i+1),
                        "trace sequence")
                before, sub, cap, after = [r["data"] for r in rows[-4:]]
                require(sub == dict(label=call["label"], argv=call["argv"], cwd=call["cwd"],
                                    timeout_s=5) and cap["label"] == call["label"], "trace mismatch")
                pins = {k: {n: b["sha256"] for n, b in v["files"].items()}
                        for k, v in before["state"].items()}
                require(pins == expected[uid], "before mismatch")
                expected[uid] = state(trial)
                require(after["state"] == {k: inventory(trial/k) for k in expected[uid]},
                        "after mismatch")
    verify(batch, frozen, expected)


def finish(output, frozen, claim_sha, seals, reason):
    traces, progress = {}, {}
    counts = dict(records=0, submissions=0, captures=0)
    for path in sorted(output.glob("*.jsonl")):
        try:
            traces[path.name] = sha(path)
            for line in path.read_bytes().splitlines():
                r = json.loads(line)
                counts["records"] += 1
                kind, d = r["kind"], r["data"]
                if kind in ("submission", "capture"):
                    counts[kind + "s"] += 1
                    progress[path.stem, d["label"]] = d.get("state", "partial")
        except Exception as exc:
            reason = reason or repr(exc)
    gaps = []
    for c in frozen["schedule"]:
        uid, label = c["uid"], c["label"]
        result = progress.get((uid, label), "unissued")
        if result != "returned":
            gaps.append(dict(uid=uid, label=label, state=result))
    n = len(frozen["schedule"])
    if traces != seals or counts != dict(records=4*n, submissions=n, captures=n):
        reason = reason or "incomplete or altered traces"
    return dict(claim_sha256=claim_sha, status="incomplete" if reason else "complete",
                reason=reason, counts=counts, gaps=gaps, traces=traces, time_ns=time.time_ns())


def run(batch, freeze, output, pin):
    claim, close = guard(batch, freeze, output)
    require(sha(freeze) == pin, "freeze digest")
    frozen = read(freeze)
    require(frozen == describe(batch), "freeze mismatch")
    output.mkdir()
    sync(output.parent)
    claim_sha = save(claim, dict(batch=str(batch), freeze=str(freeze), output=str(output),
                                 freeze_sha256=pin, time_ns=time.time_ns()))
    reason, seals = None, {}
    original = os.environ.copy()
    try:
        perform(batch, output, frozen, seals)
        require(sha(claim) == claim_sha and sha(freeze) == pin, "external drift")
    except BaseException as exc:
        reason = repr(exc)
        raise
    finally:
        os.environ.clear()
        os.environ.update(original)
        result = finish(output, frozen, claim_sha, seals, reason)
        print(save(close, result))
    require(result["status"] == "complete", result["reason"])


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "prepare":
        prepare(*map(Path, sys.argv[2:]))
    elif len(sys.argv) == 6 and sys.argv[1] == "run":
        run(*map(Path, sys.argv[2:5]), sys.argv[5])
    else:
        raise SystemExit("prepare ABS_BATCH ABS_FREEZE | run ABS_BATCH ABS_FREEZE ABS_OUTPUT SHA256")
