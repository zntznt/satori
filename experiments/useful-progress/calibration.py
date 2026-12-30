"""Synthetic sensor checks only. No product executable or trial material."""

import base64
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from observer import Trace


def raw(value):
    data = base64.b64decode(value["base64"], validate=True)
    assert len(data) == value["bytes"]
    assert hashlib.sha256(data).hexdigest() == value["sha256"]
    return data


def dummy(source):
    return [sys.executable, "-I", "-B", "-c", source]


def main():
    with TemporaryDirectory() as temp:
        root = Path(temp) / "dummy"
        packet = root / "packet"
        packet.mkdir(parents=True)
        (root / "run").mkdir()
        (packet / "sample").write_bytes(b"old")
        (packet / "link").symlink_to("sample")
        log = Path(temp) / "trace.jsonl"
        with Trace(root, log) as trace:
            trace.invoke("one", dummy(
                "open('sample','wb').write(b'new'); "
                "open('../run/note','wb').write(bytes([255]))"
            ))
            trace.invoke("two", dummy("print('created receipt')"))
            trace.invoke("three", dummy(
                "import sys; print('refused', file=sys.stderr); sys.exit(7)"
            ))
            trace.invoke("four", dummy("import time; time.sleep(4)"), timeout=0.25)
            trace.invoke("five", [str(root / "nonexistent")])

        events = [json.loads(line) for line in log.read_text().splitlines()]
        assert [e["seq"] for e in events] == list(range(1, 21))
        assert [e["kind"] for e in events] == [
            "snapshot", "submission", "capture", "snapshot"
        ] * 5
        rows = [e["data"] for e in events]
        assert raw(rows[0]["state"]["packet"]["files"]["sample"]) == b"old"
        assert raw(rows[2]["stdout"]) == b""
        after = rows[3]["state"]
        assert raw(after["packet"]["files"]["sample"]) == b"new"
        assert "unknown" in after["packet"]["files"]["link"]
        assert raw(after["run"]["files"]["note"]) == b"\xff"
        assert raw(rows[6]["stdout"]) == b"created receipt\n"
        assert after == rows[4]["state"] == rows[7]["state"]
        assert rows[10]["returncode"] == 7
        assert raw(rows[10]["stderr"]) == b"refused\n"
        assert rows[14]["state"] == "timeout" and rows[14]["returncode"] is None
        assert rows[18]["state"] == "process_error" and rows[18]["stdout"] is None
        assert rows[19]["state"] == after
    print("Dummy trace checks complete: 5 launch attempts, 20 ordered records.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required; disable Python optimization.")
    main()
