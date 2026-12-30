"""Opt-in local inference against an isolated, disposable owner review."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time

import controller
import dispatch


def trial(runtime):
    c = controller.Controller("test_wrong_source")
    try:
        c.setUp()
        c.file.write_text(json.dumps(dict(c.spec, attempts=["qwen2.5-1.5b"])))
        c.ready()
        cmd = [dispatch.CLI, "work", "controller", c.store, "draft", runtime, "30", "--json"]
        with subprocess.Popen(cmd, cwd=c.tmp, env={}, start_new_session=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as worker:
            time.sleep(.5)
            c.assertIsNone(worker.poll())
            c.assertIsNone(c.row().get("progress"))
            session = c.session("1\n2\nNeeds to be clearer\nyes\nq\n")
            c.assertIn("may start immediately", session)
            record = c.history()[-1]
            c.assertEqual(record["action"]["version"], "owner-intervention-v3")
            d = c.store / ".history" / (".turn-" + record["token"])
            until = time.monotonic() + 70
            while not (d / "claim.json").exists() and worker.poll() is None and time.monotonic() < until:
                time.sleep(.2)
            live = c.row()["progress"]
            if live["status"] == "running":
                c.assertIn("already claimed", c.run_once()["error"])
            output, errors = worker.communicate(timeout=100)
            c.assertEqual(worker.returncode, 0, (output[:250], errors[:250]))
            c.assertEqual(json.loads(output)["state"], "response_ready")
        after = c.row()["progress"]
        c.assertEqual((after["status"], after["attempts_used"]), ("response_ready", 1))
        c.assertIn("already claimed", c.run_once()["error"])
        c.assertEqual(c.inventory(), c.before)
        c.assertEqual(c.target.read_text(), c.source)
        raw = (d / "response.json").read_bytes()
        c.assertEqual(json.loads(output)["response"], sha256(raw).hexdigest())
        c.assertFalse((d / "proposal.json").exists())
        print(json.dumps(dict(during=live["status"], after=after, raw=json.loads(raw))))
        (d / "response.json").write_text('"edited"')
        c.assertEqual(c.row()["progress"]["blocker"], "controller_evidence")
    finally:
        c.doCleanups()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-one-local-turn", action="store_true", required=True)
    p.add_argument("runtime", type=Path)
    trial(p.parse_args().runtime)
