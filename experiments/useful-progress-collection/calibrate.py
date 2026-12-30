"""Retained synthetic exercises only. No product, P2 batches or trial calls."""
from pathlib import Path
import os
import sys
import time
from unittest.mock import patch

import collector as c
from calibration import raw

DUMMY = b"""#!/usr/bin/python3
import os, sys, time
from pathlib import Path
home = Path(os.environ["HOME"])
assert not list(home.iterdir())
assert os.environ["TZ"] == "UTC" and os.environ["LC_ALL"] == "C"
packet = Path("sample")
if sys.argv[1] == "handoff":
    packet.write_bytes(b"new")
    Path("../run/note").write_bytes(b"\\xff")
elif sys.argv[1] == "refuse":
    os.write(2,b"refused")
    sys.exit(7)
elif sys.argv[1] == "false":
    os.write(1,b"created receipt\\xff")
elif sys.argv[1] == "delay":
    os.write(1,b"partial")
    time.sleep(10)
else:
    os.write(1, b"ok")
"""


def exercise(root, mode):
    batch = root / mode
    batch.mkdir()
    (batch / "manifest.json").write_bytes(b"{}")
    trial = batch / "dummy"
    (trial / "packet").mkdir(parents=True)
    (trial / "packet/sample").write_bytes(b"old")
    (trial / "run").mkdir()
    cli = root / "dummy-cli"
    words = ["handoff", "ok"]
    if mode == "normal":
        words = ["refuse", "ok", "handoff", "false", "delay", "missing"]
    schedule = [dict(uid="dummy", label=word,
                     argv=[str(root / "nonexistent" if word == "missing" else cli), word],
                     cwd=str(trial / "packet")) for word in words]
    stub = dict(schedule=schedule, expires_unix=int(time.time()) + 600,
                binaries=dict(original=dict(path=str(cli), sha256=c.sha(cli))),
                ready=dict(dummy=c.state(trial)), construction={},
                manifest_sha256=c.sha(batch / "manifest.json"))
    freeze = root / (mode + ".freeze")
    output = root / (mode + ".out")
    verify = c.verify
    calls = 0

    def inject(*args):
        nonlocal calls
        calls += 1
        if calls == 2:
            if mode == "interrupt":
                raise KeyboardInterrupt
            if mode == "drift":
                (trial / "packet/sample").write_bytes(b"unscheduled")
        verify(*args)

    with patch.object(c, "describe", return_value=stub), patch.object(c, "verify", inject):
        c.prepare(batch, freeze)
        pin = c.sha(freeze)
        try:
            c.run(batch, freeze, output, pin)
            assert mode == "normal"
        except KeyboardInterrupt:
            assert mode == "interrupt"
        except ValueError as exc:
            assert mode == "drift" and "endpoint drift" in str(exc)
        retry = root / (mode + ".retry")
        try:
            c.run(batch, freeze, retry, pin)
            raise AssertionError("replay")
        except ValueError as exc:
            assert "already exists" in str(exc) and not retry.exists()

    close = c.read(root / (mode + ".p3-close.json"))
    assert close["claim_sha256"] == c.sha(root / (mode + ".p3-claim.json"))
    path = output / "dummy.jsonl"
    assert close["traces"] == {path.name: c.sha(path)}
    events = [c.json.loads(line) for line in path.read_bytes().splitlines()]
    n = len(words) if mode == "normal" else 1
    assert [r["seq"] for r in events] == list(range(1, 4*n+1))
    assert [r["kind"] for r in events] == ["snapshot", "submission", "capture", "snapshot"] * n
    rows = [r["data"] for r in events]
    assert [r["label"] for r in rows[1::4]] == words[:n]
    if mode != "normal":
        assert close["status"] == "incomplete" and close["gaps"] == [
            dict(uid="dummy", label="ok", state="unissued")]
        return
    assert close["status"] == "complete"
    refusal, ok, silent, false, delay, error = rows[2::4]
    assert raw(refusal["stderr"]) == b"refused" and refusal["returncode"] == 7
    assert raw(ok["stdout"]) == b"ok" and raw(ok["stderr"]) == b"" and ok["returncode"] == 0
    assert raw(silent["stdout"]) == raw(silent["stderr"]) == b""
    after = rows[11]["state"]
    assert raw(rows[8]["state"]["packet"]["files"]["sample"]) == b"old"
    assert raw(after["packet"]["files"]["sample"]) == b"new"
    assert raw(after["run"]["files"]["note"]) == b"\xff"
    assert raw(false["stdout"]) == b"created receipt\xff" and rows[15]["state"] == after
    assert delay["state"] == "timeout" and raw(delay["stdout"]) == b"partial"
    assert error["state"] == "process_error" and error["stdout"] is None
    assert delay["returncode"] is error["returncode"] is None


if __name__ == "__main__":
    c.require(__debug__, "assertions required")
    os.umask(0o077)
    root = Path(sys.argv[1])
    root.mkdir()
    c.private(root)
    cli = root / "dummy-cli"
    cli.write_bytes(DUMMY)
    cli.chmod(0o700)
    for mode in ("normal", "interrupt", "drift"):
        exercise(root, mode)
    print("Synthetic CAL01–12 passed")
