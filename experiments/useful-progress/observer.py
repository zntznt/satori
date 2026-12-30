"""Offline endpoint recorder for small, trusted, single-process lab commands."""

import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time


def blob(data):
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "base64": base64.b64encode(data).decode("ascii"),
    }


def inventory(directory):
    # Only a complete listing supports absence of a name.
    try:
        if not stat.S_ISDIR(directory.lstat().st_mode):
            return {"unknown": "not a plain directory"}
        paths = sorted(directory.iterdir())
    except OSError as exc:
        return {"unknown": str(exc)}

    files = {}
    for path in paths:
        try:
            if not stat.S_ISREG(path.lstat().st_mode):
                files[path.name] = {"unknown": "not a plain file"}
                continue
            with path.open("rb") as stream:
                data = stream.read(8_388_609)
            files[path.name] = (
                blob(data) if len(data) <= 8_388_608 else {"unknown": "over 8 MiB"}
            )
        except OSError as exc:
            files[path.name] = {"unknown": str(exc)}
    return {"files": files}


class Trace:
    """One fresh external JSONL file per trace. Single writer, sequential calls."""

    def __init__(self, root, path):
        self.root = Path(root).resolve(strict=True)
        self.path = Path(path).resolve()
        if self.root in self.path.parents or self.path == self.root:
            raise ValueError("trace must be external to trial")
        self.seq = 0

    def __enter__(self):
        self.stream = self.path.open("x", encoding="ascii")
        return self

    def __exit__(self, *args):
        self.stream.close()

    def record(self, kind, **fields):
        self.seq += 1
        event = {
            "seq": self.seq, "monotonic_ns": time.monotonic_ns(),
            "unix_ns": time.time_ns(), "kind": kind, "data": fields,
        }
        self.stream.write(json.dumps(event, allow_nan=False) + "\n")
        self.stream.flush()
        os.fsync(self.stream.fileno())

    def snapshot(self, label):
        state = {name: inventory(self.root / name) for name in ("run", "packet")}
        self.record("snapshot", label=label, state=state)
        return state

    def invoke(self, label, argv, *, timeout=5):
        """Record one launch attempt. No policy filtering or retries."""
        cwd = self.root / "packet"
        argv = list(map(os.fsdecode, argv))
        self.snapshot(label + ":before")
        self.record("submission", label=label, argv=argv,
                    cwd=str(cwd), timeout_s=timeout)
        try:
            child = subprocess.run(
                argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            outcome = {
                "state": "timeout", "returncode": None,
                "stdout": None if exc.stdout is None else blob(exc.stdout),
                "stderr": None if exc.stderr is None else blob(exc.stderr),
            }
        except OSError as exc:
            outcome = {"state": "process_error", "error": str(exc),
                       "returncode": None, "stdout": None, "stderr": None}
        else:
            outcome = {"state": "returned", "returncode": child.returncode,
                       "stdout": blob(child.stdout), "stderr": blob(child.stderr)}
        self.record("capture", label=label, **outcome)
        self.snapshot(label + ":after")
        return outcome
