"""Opt-in, real offline inference. Not part of unattended test discovery."""
import argparse
import json
from pathlib import Path
import subprocess
import time

import dispatch
import local_copy


def trial(route, runtime, feedback):
    case = local_copy.LocalCopy("test_stale")
    try:
        case.setUp()
        case.request(feedback)
        start = time.monotonic()
        result = subprocess.run([dispatch.CLI, "work", route, case.store, "draft",
                                 case.token, runtime, "--json"], env={}, cwd=case.tmp,
                                capture_output=True, timeout=105)
        elapsed = round(time.monotonic() - start, 2)
        if not (case.claim / "response.json").is_file():
            raise RuntimeError(result.stdout[:200])
        response = json.loads((case.claim / "response.json").read_text())
        try:
            status = case.report()
        except AssertionError:
            print(json.dumps(dict(route=route, feedback=feedback, response=response,
                                  error=result.stdout[:250].decode(errors="replace"))), flush=True)
            raise
        accepted = status["reason"] == "reviewable"
        if accepted != (result.returncode == 0) or accepted != (case.claim / "proposal.json").exists():
            raise RuntimeError("publication does not match the recorded check")
        return dict(feedback=feedback, model=status["model"], elapsed=elapsed,
                    response=response,
                    reason=status["reason"])
    finally:
        case.doCleanups()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--run-four-local-turns", action="store_true", required=True)
    args.add_argument("small", type=Path)
    args.add_argument("large", type=Path)
    options = args.parse_args()
    for feedback in ["Needs to be clearer", "Tell me why the list is empty and how to get my reviews back"]:
        for route, runtime in [("local-copy", options.small), ("local-copy-large", options.large)]:
            print(json.dumps(trial(route, runtime, feedback)), flush=True)
