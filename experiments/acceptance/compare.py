"""Compare prebuilt Bloodwork 01/02 candidates in two trusted directories."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time


def fixtures(folder):
    return subprocess.check_output(["node", "cases.mjs"], cwd=folder).splitlines()


def run(folder, command, data):
    start = time.perf_counter_ns()
    result = subprocess.run(command, cwd=folder, input=data, check=True,
                            stdout=subprocess.PIPE, timeout=15)
    return (time.perf_counter_ns() - start) / 1e6, result.stdout.splitlines()


def compare(before, after, release):
    baseline = fixtures(before)
    expanded = fixtures(after)
    if len(baseline) != 152 or baseline != expanded[:152] or len(expanded) != 688:
        raise ValueError("Expected Bloodwork 01 and 02 fixtures with identical prefix")
    tables = expanded[-512:]
    off = []
    for line in tables:
        case = json.loads(line)
        del case["agreement"]["corroborate"]
        off.append(json.dumps(case, separators=(",", ":")).encode())
    legacy = b"\n".join(baseline) + b"\n"
    jobs = {
        "original": (before, legacy),
        "updated": (after, legacy),
        "off": (after, b"\n".join(off) + b"\n"),
        "on": (after, b"\n".join(tables) + b"\n"),
    }
    commands = {
        "Python": [sys.executable, "assess.py"],
        "Go": ["./assess-go"],
        "Rust": ["./rust/target/release/assess" if release else "./rust/target/debug/assess"],
        "Blood": ["./assess-blood-release" if release else "./assess-blood"],
    }
    print("Median ms per fresh process (9 rounds); columns:", *jobs)
    for language, command in commands.items():
        outputs = {k: run(d, command, data)[1] for k, (d, data) in jobs.items()}
        if (len(outputs["original"]) != 152 or outputs["original"] != outputs["updated"]
                or outputs["off"] != [b"close"] * 512 or len(outputs["on"]) != 512):
            raise ValueError(f"Unexpected baseline: {language}")
        samples = {k: [] for k in jobs}
        keys = list(jobs)
        for i in range(9):
            for k in keys[i % 4:] + keys[:i % 4]:
                d, data = jobs[k]
                ms, output = run(d, command, data)
                if output != outputs[k]:
                    raise ValueError(f"Unstable output: {language} {k}")
                samples[k].append(ms)
        print(language, *(f"{statistics.median(samples[k]):.2f}" for k in jobs),
              "accepted with rule:", outputs["on"].count(b"close"))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--release"]):
        raise SystemExit("Usage: python3 compare.py PATH_TO_BLOODWORK_01_ACCEPTANCE [--release]")
    compare(Path(sys.argv[1]).resolve(), Path(__file__).resolve().parent, len(sys.argv) == 3)
