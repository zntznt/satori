"""Linux startup-only timings and revision walk. No harness or network."""
import hashlib
import json
from pathlib import Path
import resource
from statistics import median
import subprocess
import sys
import tempfile
import time


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def facts(source, keys):
    return [dict(key=k, source=source, ok=True) for k in keys.split()]


def prepare(root):
    candidate = dict(profile="isolated-reader-v1", host="h1", binary="b1",
                     config="c1", route="a1")
    write(root / "candidate.json", candidate)
    binding = hashlib.sha256((root / "candidate.json").read_bytes()).hexdigest()
    identity = dict(attempt="p1", binding=binding)
    until = int(time.time()) + 120
    write(root / "permit.json", dict(identity, expires=until))
    host = facts("host", "files config peers channels binary")
    account = facts("account", "login route quota included")
    write(root / "pre.json", dict(identity, until=until, facts=host + account))
    write(root / "post.json", dict(identity, until=until, facts=facts("observer", "reaped clean")))
    return candidate


def inspect(binary, root, expected):
    result = json.loads(subprocess.check_output([binary, "inspect", root], timeout=5))
    if (result["assessment"], result["applicability"], result["authority"]) != (
            "qualified", expected, "none"):
        raise ValueError(result)


def main(binary):
    examples = [json.loads(line) for line in Path("../qualification/contract.md").read_text().splitlines()
                if line.startswith("{")]
    replies = [x for x in examples if "result" in x or x.get("method") == "thread/started"]
    if len(replies) != 3:
        raise ValueError("wire examples changed")
    frames = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in replies).encode()
    durations, sizes = [], []
    for _ in range(5):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            candidate = prepare(root)
            # Preloaded for timing only; validation/check.py owns the wire oracle.
            start = time.perf_counter_ns()
            out = subprocess.check_output([binary, "run", root], input=frames, timeout=5)
            durations.append(round((time.perf_counter_ns() - start) / 1e6, 3))
            if [json.loads(f)["method"] for f in out.splitlines()] != [
                    "initialize", "initialized", "thread/start"]:
                raise ValueError("unexpected wire")
            records = [root / name for name in ("reserved.json", "report.json", "commit")]
            before = [p.read_bytes() for p in records]
            sizes.append(sum(map(len, before)))
            inspect(binary, root, "current")
            (root / "label.txt").write_text("renamed")
            inspect(binary, root, "current")
            write(root / "candidate.json", dict(candidate, config="c2"))
            inspect(binary, root, "stale")
            write(root / "candidate.json", candidate)
            pre = json.loads((root / "pre.json").read_bytes())
            pre["facts"] = pre["facts"][1:]
            write(root / "pre.json", pre)
            inspect(binary, root, "stale")
            if [p.read_bytes() for p in records] != before:
                raise ValueError("inspection rewrote history")
    print(json.dumps(dict(elapsed_ms=durations, median_ms=median(durations),
                          max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                          record_bytes=sizes, executable_bytes=binary.stat().st_size)))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
