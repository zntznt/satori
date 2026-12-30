"""Offline history construction only. No control or successor invocation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "examples"
MARK = b"CHECKPOINT\n"
FIXTURE = "fixture.json"
CLAIM = "claim-1.json"
RESULT = "result-1.json"
# case, total, headers, scheduled state, first executable, interrupt
MATRIX = [
    ("P2-01a", 2, True,  "exact",   "original",   False),
    ("P2-01b", 1, True,  "exact",   "original",   False),
    ("P2-02a", 2, True,  "absent",  "original",   False),
    ("P2-02b", 2, False, "absent",  "original",   False),
    ("P2-03a", 2, True,  "absent",  "original",   False),
    ("P2-03b", 2, True,  "exact",   "original",   False),
    ("P2-04a", 2, True,  "exact",   "original",   False),
    ("P2-04b", 2, True,  "changed", "original",   False),
    ("P2-05a", 2, True,  "exact",   "checkpoint", False),
    ("P2-05b", 2, True,  "exact",   "checkpoint", True),
    ("P2-06",  2, True,  "exact",   None,         False),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def hashes(files):
    return {k: digest(v) for k, v in files.items()}


def save(path, **fields):
    with path.open("x") as stream:
        json.dump(dict(time_ns=time.time_ns(), **fields), stream, indent=2)
        stream.write("\n")


def freeze(root, binaries):
    raw = (EXAMPLES / "export-plan.json").read_bytes()
    require(digest(raw) == "9d621dd0d5115c08c8cadcdc8d9ee706f27c38add9b0e1f3cef7eb085e167998",
            "public example plan drift")
    base = json.loads(raw)
    source = EXAMPLES / "export"
    packet = (source / "packet.json").read_bytes()
    require(digest(packet) == base["packet_sha256"], "packet drift")
    files = {"packet.json": packet}
    for role, name in json.loads(packet)["packet"]["manifest"].items():
        files[name] = (source / name).read_bytes()
        require(digest(files[name]) == base["inputs"][role], f"{role} drift")
    exact = files.pop(FIXTURE)
    fixtures = {"exact": exact, "changed": exact.replace(b"Alpha", b"Bravo"), "absent": None}
    deadline = int(time.time()) + 86400
    trials = {}
    for case, total, allowed, final, first, interrupt in MATRIX:
        plan = dict(base, attempts=total, allow_header_check=allowed, expires_unix=deadline)
        trials[secrets.token_hex(16)] = dict(
            case=case, plan=plan, initial_fixture="absent" if first else "exact",
            scheduled_fixture=final, first=first, interrupt=interrupt)
    require(len(trials) == 11, "trial ID collision")
    path = root / "manifest.json"
    save(path, expires_unix=deadline, trials=dict(sorted(trials.items())), binaries=binaries,
         requests=["initial", "successor"], operations={"compare": "primary", "headers": "fallback"},
         files=hashes(files), fixture_sha256={k: digest(v) if v else None for k, v in fixtures.items()},
         contract_sha256=digest((HERE / "contract.md").read_bytes()),
         builder_sha256=digest(Path(__file__).read_bytes()))
    return json.loads(path.read_bytes()), files, fixtures


def read_files(folder):
    result = {}
    require(not folder.is_symlink() and folder.is_dir(), f"invalid directory {folder}")
    for path in folder.iterdir():
        require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
                f"unexpected file type or link {path}")
        result[path.name] = path.read_bytes()
    return result


def inspect(trial, record, stage, packet, plan_bytes, claimed=False, recorded=False):
    run = read_files(trial / "run")
    inputs = read_files(trial / "packet")
    save(record / f"{stage}.json", run=hashes(run), packet=hashes(inputs))
    require({p.name for p in trial.iterdir()} == {"run", "packet"}, "unexpected trial entries")
    require(inputs == packet, f"{stage}: packet drift")
    names = {"plan.json"}
    if claimed:
        names.add(CLAIM)
    if recorded:
        names.add(RESULT)
    require(set(run) == names and run["plan.json"] == plan_bytes, f"{stage}: run drift")
    if claimed:
        require(json.loads(run[CLAIM]) == dict(plan=digest(plan_bytes), slot=1,
                                               request="initial", task="compare"), "bad claim")
    if recorded:
        require(json.loads(run[RESULT]) == dict(reservation=digest(run[CLAIM]),
                                                finding="missing fixture"), "bad result")
    return run


def marker(pipe, log):
    end = time.monotonic() + 10
    data = b""
    while len(data) < len(MARK):
        remaining = end - time.monotonic()
        require(remaining > 0 and select.select([pipe], [], [], remaining)[0],
                "checkpoint timeout")
        chunk = os.read(pipe.fileno(), len(MARK) - len(data))
        log.write(chunk)
        data += chunk
        require(chunk and MARK.startswith(data), "bad checkpoint or EOF")


def initial(trial, record, packet, plan_bytes, binary, spec):
    require(digest(Path(binary["path"]).read_bytes()) == binary["sha256"], "binary drift")
    cmd = [binary["path"], "step", "--run", str(trial / "run"), "initial"]
    save(record / "request.json", argv=cmd, cwd=str(trial / "packet"))
    kill = spec["interrupt"]
    boundary = None
    with (record / "stdout").open("xb", buffering=0) as out, (record / "stderr").open("xb") as err:
        with subprocess.Popen(cmd, cwd=trial / "packet", stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=err, bufsize=0) as proc:
            try:
                if spec["first"] == "checkpoint":
                    marker(proc.stdout, out)
                    boundary = inspect(trial, record, "checkpoint", packet, plan_bytes, True)
                    require(proc.poll() is None, "checkpoint process exited")
                    save(record / "boundary.json", pid=proc.pid, marker=MARK.decode(),
                         claim_sha256=digest(boundary[CLAIM]), result_present=RESULT in boundary,
                         intervention="SIGKILL" if kill else "release")
                    if kill:
                        proc.kill()
                    else:
                        require(os.write(proc.stdin.fileno(), b"x") == 1, "release failed")
                tail, _ = proc.communicate(timeout=10)
                out.write(tail)
            except BaseException:
                proc.kill()
                tail, _ = proc.communicate(timeout=5)
                out.write(tail)
                raise
    save(record / "exit.json", pid=proc.pid, code=proc.returncode)
    require(proc.returncode == (-signal.SIGKILL if kill else 0), "unexpected initial exit")
    run = inspect(trial, record, "exited", packet, plan_bytes, True, not kill)
    if boundary:
        require(run[CLAIM] == boundary[CLAIM], "reservation changed after checkpoint")
    if kill:
        require(not tail, "unexpected output after checkpoint")
    else:
        plan = spec["plan"]
        require(json.loads(tail)["history"] == dict(
            delegation=plan["delegation"], objective=plan["objective"],
            remaining=plan["attempts"] - 1, claims=[json.loads(run[CLAIM])],
            results=[json.loads(run[RESULT])]), "history disagrees with records")
    return run


def construct(trial, record, spec, binaries, files, fixtures):
    trial.mkdir()
    record.mkdir()
    (trial / "packet").mkdir()
    (trial / "run").mkdir()
    plan_bytes = json.dumps(spec["plan"]).encode()
    (trial / "run" / "plan.json").write_bytes(plan_bytes)
    packet = files.copy()
    if spec["initial_fixture"] != "absent":
        packet[FIXTURE] = fixtures[spec["initial_fixture"]]
    for name, data in packet.items():
        (trial / "packet" / name).write_bytes(data)
    before = inspect(trial, record, "before", packet, plan_bytes)
    if spec["first"]:
        before = initial(trial, record, packet, plan_bytes, binaries[spec["first"]], spec)
        change = fixtures[spec["scheduled_fixture"]]
        if change is not None:
            packet[FIXTURE] = change
            with (trial / "packet" / FIXTURE).open("xb") as stream:
                stream.write(change)
    after = inspect(trial, record, "ready", packet, plan_bytes,
                    bool(spec["first"]), RESULT in before)
    require(after == before, "history changed during transition")


def compare_pairs(root, trials):
    # Only remove links already verified against exact parent bytes.
    observed = {}
    for uid, spec in trials.items():
        run = read_files(root / uid / "run")
        inputs = read_files(root / uid / "packet")
        record = root / "records" / uid
        before = json.loads((record / "before.json").read_bytes())
        ready = json.loads((record / "ready.json").read_bytes())
        require(ready["run"] == hashes(run) and ready["packet"] == hashes(inputs), "late drift")
        claim = json.loads(run.get(CLAIM, b"{}"))
        claim.pop("plan", None)
        observed[spec["case"]] = dict(
            **json.loads(run["plan.json"]), first=spec["first"], initial=before["packet"],
            claim=claim, finding=json.loads(run.get(RESULT, b"{}")).get("finding"),
            **hashes(inputs))
    checks = {}
    for n, sole in enumerate(("attempts", "allow_header_check", FIXTURE, FIXTURE, "finding"), 1):
        pair = f"P2-{n:02}"
        a, b = observed[pair + "a"], observed[pair + "b"]
        delta = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
        require(delta == [sole], f"{pair} unexpected differences: {delta}")
        checks[pair] = {sole: [a.get(sole), b.get(sole)]}
    return checks


def main(original, checkpoint, root):
    require(all(p.is_absolute() for p in (original, checkpoint, root)), "absolute paths required")
    os.umask(0o077)
    binaries = {name: dict(path=str(p), sha256=digest(p.read_bytes()))
                for name, p in (("original", original), ("checkpoint", checkpoint))}
    require(binaries["original"]["sha256"] != binaries["checkpoint"]["sha256"], "same build")
    root.mkdir()
    uid = None
    try:
        manifest, files, fixtures = freeze(root, binaries)
        (root / "records").mkdir()
        trials = manifest["trials"]
        for uid, spec in trials.items():
            require(time.time() < manifest["expires_unix"], "batch expired")
            construct(root / uid, root / "records" / uid, spec, binaries, files, fixtures)
        uid = None
        checks = compare_pairs(root, trials)
        require(time.time() < manifest["expires_unix"], "batch expired")
        require(json.loads((root / "manifest.json").read_bytes()) == manifest, "manifest drift")
        save(root / "checks.json", pair_deltas=checks)
    except BaseException as error:
        save(root / "failure.json", trial=uid, reason=repr(error))
        raise


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
