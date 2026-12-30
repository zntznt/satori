"""Linux smoke measurements. No live provider. Run from the experiment root."""
import hashlib
import json
from pathlib import Path
import resource
from statistics import median
import subprocess
import sys
import tempfile
import time


def main(binary):
    durations = []
    sizes = []
    for _ in range(5):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            text = b"Add 2 and 3."
            permit = dict(reader="r1", id="i1", input=hashlib.sha256(text).hexdigest(),
                          model="mock-v1", host_ok=True, quota_ok=True, included=True,
                          expires=int(time.time()) + 120)
            (root / "reader.txt").write_bytes(b"r1")
            (root / "i1.txt").write_bytes(text)
            (root / "i1.json").write_text(json.dumps(permit))
            # Preloaded frames for timing only. The black-box suite checks ordering.
            ids = dict(thread="t1", turn="u1")
            frames = [
                dict(type="ready", model="mock-v1", thread="t1", isolated=True, tools=False),
                dict(type="final", text="5", **ids),
                dict(type="usage", tokens=17, **ids),
                dict(type="done", model="mock-v1", **ids),
            ]
            data = "".join(json.dumps(item) + "\n" for item in frames).encode()
            start = time.perf_counter_ns()
            run = subprocess.run([binary, root, "i1"], input=data, stdout=subprocess.PIPE,
                                 check=True, timeout=5)
            durations.append(round((time.perf_counter_ns() - start) / 1e6, 3))
            if [json.loads(s)["type"] for s in run.stdout.splitlines()] != ["start", "turn"]:
                raise SystemExit("unexpected exchange")
            if json.loads((root / "i1.receipt").read_bytes())["answer"] != "5":
                raise SystemExit("missing answer")
            sizes.append(sum((root / ("i1." + name)).stat().st_size
                             for name in ("reserved", "usage", "receipt", "lock")))
    print(json.dumps(dict(elapsed_ms=durations, median_ms=median(durations),
                          max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                          record_bytes=sizes, executable_bytes=binary.stat().st_size)))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
