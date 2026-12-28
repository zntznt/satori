"""Optional smoke measurement. Use only trusted, prebuilt candidates."""
from pathlib import Path
import statistics
import subprocess
import sys
import time


def measure(command):
    cases = Path(__file__).with_name("cases.mjs")
    subprocess.run(["node", str(cases), *command], check=True)
    data = subprocess.check_output(["node", str(cases)])
    samples = []
    for _ in range(7):
        start = time.perf_counter_ns()
        subprocess.run(command, input=data, stdout=subprocess.PIPE, check=True, timeout=30)
        samples.append((time.perf_counter_ns() - start) / 1_000_000)
    print(f"Median of 7 fresh processes: {statistics.median(samples):.2f} ms")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 sample.py COMMAND [ARG ...]")
    measure(sys.argv[1:])
