"""Optional integration: python3 tests/fleet_contract.py /path/to/fleet

Run the actual Fleet CLI and capacity probe with disposable local usage
records. Do not launch a job, read provider sessions or depend on idle RAM.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROFILE = (ROOT / "examples/work/resources.json").read_text()


def check(executable):
    case = unittest.TestCase()
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        (home / "fleet").symlink_to(executable.resolve(strict=True))
        state = home / ".local/state/fleet"
        state.mkdir(parents=True)
        env = dict(HOME=folder, PATH=folder + ":" + os.environ["PATH"],
                   PYTHONDONTWRITEBYTECODE="1")

        def put(name, used, age=0):
            now = int(time.time())
            data = dict(at=now-age, checked=now, windows={"weekly": [used, now+600, 604800]})
            (state / (name+".json")).write_text(json.dumps(data))

        def probe(fleet, quota, bp, **markers):
            result = subprocess.run([ROOT / "scripts/codex-capacity", home, PROFILE, "--observe"],
                                    env={**env, **markers}, capture_output=True, timeout=8)
            data = json.loads(result.stdout)
            case.assertEqual((data["fleet"], data["quota"], data["used_bp"]), (fleet, quota, bp))
            passed = all(data[k] == "pass" for k in ("fleet", "quota", "memory", "job_storage", "pressure"))
            case.assertEqual(result.returncode, 0 if passed else 75)
            print(f"Fleet: {fleet}, Satori quota: {quota}, observed bp: {bp}")

        put("codex", 74.99)
        probe("pass", "pass", 7499)
        put("codex-peer", 75)
        probe("pass", "hold", 7500)
        put("codex-peer", 85)
        probe("hold", "unknown", -1)
        put("codex-peer", 85, age=901)
        put("claude", 90)
        probe("hold", "unknown", -1, CLAUDECODE="1")
        put("claude", 10)
        probe("pass", "pass", 7499, CLAUDECODE="1")
        put("codex", 12, age=901)
        probe("hold", "unknown", -1)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
