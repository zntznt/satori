"""Opt-in Linux cancellation trial. One disposable review, explicit turn cap."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import dispatch
from live_correction import evidence, snapshot
from stop_revision import Stop


class Inconclusive(Exception):
    pass


def sample(pid, runtime, depth=0):
    """Observe only this controller's process tree, never model or prompt contents."""
    proc = Path("/proc") / str(pid)
    try:
        if (proc / "exe").samefile(runtime / "bin/llama-completion"):
            model = str(runtime / "model.gguf")
            if model in (proc / "maps").read_text():
                fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
                return (pid, fields[19]), int(fields[11]) + int(fields[12])
        if depth < 3:
            for path in (proc / "task").glob("*/children"):
                for child in path.read_text().split():
                    found = sample(int(child), runtime, depth + 1)
                    if found:
                        return found
    except (FileNotFoundError, ProcessLookupError):
        pass
    return None


def observe(worker, runtime, previous=None):
    ticks = os.sysconf("SC_CLK_TCK")
    until = time.monotonic() + (40 if previous is None else 5)
    first = previous
    while worker.poll() is None and time.monotonic() < until:
        observed = sample(worker.pid, runtime)
        if observed:
            if not first:
                first = observed
            if first[0] != observed[0]:
                raise Inconclusive("model identity changed")
            delta = (observed[1] - first[1]) / ticks
            if delta >= (0.05 if previous else 0.30):
                return observed, delta
        time.sleep(.015)
    raise Inconclusive("could not establish overlapping model activity")


def after_commit(worker, runtime, marker, identity):
    # Sample immediately after durable revocation appears, not after the
    # menu renders another page and exits. A lease alone is not sufficient.
    until = time.monotonic() + 12
    while worker.poll() is None and time.monotonic() < until:
        if marker.exists():
            after = sample(worker.pid, runtime)
            if not after or after[0] != identity:
                break
            _, delta = observe(worker, runtime, after)
            return delta
        time.sleep(.005)
    raise Inconclusive("no matching model after stop marker")


def recover(c, cmd, large):
    # First model only. A missing second runtime must not burn slot two.
    run = subprocess.run(cmd, cwd=c.tmp, env={}, capture_output=True, timeout=115)
    c.assertEqual(run.returncode, 2, (run.stdout[:250], run.stderr[:250]))
    c.assertIn("unverified", json.loads(run.stdout)["error"])
    row = c.row()
    x = row["execution"]
    c.assertEqual((x["controller"], x["issue"]), ("stopped", "runtime_unverified"))
    c.assertIn("Cannot verify qwen2.5-1.5b", c.session("b\n1\nq\n"))
    c.assertEqual(row["progress"]["status"], "correction_pending")
    c.assertEqual((row["progress"]["attempts_used"], x["remaining"]), (1, 1))
    c.assertFalse(c.second.exists())
    print(json.dumps(dict(recovery=x, first="preserved", restart="second runtime only")), flush=True)
    return [*cmd[:5], c.tmp / "absent-first", "0", large, "--json"]


def trial(small, large):
    c = Stop("test_spent_worker_drains_without_retry")
    try:
        c.setUp()
        c.request_pair()
        history = c.history()
        cmd = [dispatch.CLI, "work", "controller", c.store, "draft",
               small, "0", c.tmp / "absent-second", "--json"]
        if large:
            cmd = recover(c, cmd, large)
        first_records = snapshot(c.root)
        runtime = large or small
        slot = 2 if large else 1
        with subprocess.Popen(cmd, cwd=c.tmp, env={}, start_new_session=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as worker:
            before, cpu_before = observe(worker, runtime)
            row = c.row()
            if row["progress"]["status"] != "running":
                raise Inconclusive("missed running state")
            x = row["execution"]
            expected = ("correcting", "qwen2.5-1.5b") if large else ("drafting", "qwen2.5-0.5b")
            c.assertEqual((x["controller"], x["attempt"]), ("active", slot))
            c.assertEqual((x["phase"], x["model"]), expected)
            index = row["eligible"].index("stop_revision") + 1
            marker = c.store / ".history/.revoked-draft.json"
            c.assertFalse(marker.exists())
            with ThreadPoolExecutor(1) as observers:
                post = observers.submit(after_commit, worker, runtime, marker, before[0])
                menu = c.session(f"1\n{index}\nyes\nq\n")
                overlap = True
                try:
                    cpu_after = post.result()
                except Inconclusive:
                    overlap = False
                    cpu_after = None
            if "Stop recorded" not in menu and worker.poll() is not None:
                raise Inconclusive("missed stop window")
            c.assertIn("Stop recorded", menu)
            during = "Stop requested" in menu
            print(json.dumps(dict(model=x["model"], phase=x["phase"], same_process=overlap,
                                  cpu_seconds_before=cpu_before, cpu_seconds_after=cpu_after,
                                  menu_stop_requested=during)), flush=True)
            output, errors = worker.communicate(timeout=80)
            c.assertEqual(worker.returncode, 3, (output[:250], errors[:250]))
            result = json.loads(output)
        attempt = c.second if large else c.root
        c.assertEqual(result, json.loads((attempt / "result.json").read_bytes()))
        c.assertEqual((result["state"], result["response"]), ("withheld", ""))
        c.assertEqual(sorted(p.name for p in attempt.iterdir()), ["claim.json", "result.json"])
        c.assertFalse((c.root / "review").exists())
        if large:
            current = snapshot(c.root)
            c.assertEqual({k: current[k] for k in first_records}, first_records)
            claim = json.loads((c.second / "claim.json").read_bytes())
            c.assertEqual(claim["evaluation"], first_records["evaluation.json"])
        final = c.row()["progress"]
        c.assertEqual((final["status"], final["attempts_used"]), ("stopped", slot))
        c.assertEqual(final["stop"], json.loads(marker.read_bytes()))
        c.assertEqual(final["stop"]["action"]["stage"], "running")
        c.assertIn("Stopped.", c.session("1\nh\nq\n"))
        c.assertEqual(c.policy()["status"], "revoked")
        saved = snapshot(c.store)
        c.assertIn("inactive", c.resume()["error"])
        c.assertEqual(c.stop(final["stop"]["token"])["status"], "already_recorded")
        c.assertEqual(snapshot(c.store), saved)
        c.assertEqual(c.row()["progress"], final)
        c.assertEqual(c.history(), history)
        c.assertEqual(c.inventory(), c.before)
        c.assertEqual(c.target.read_text(), c.source)
        print(json.dumps(dict(after=final["status"], attempts=final["attempts_used"],
                              worker=result["state"], restart="refused", publication=False)))
        if not overlap or not during:
            raise Inconclusive("missing model overlap or owner-visible draining state")
    finally:
        if hasattr(c, "root"):
            evidence(c.root)
        c.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-one-local-turn", action="store_true")
    mode.add_argument("--recover-and-stop-two-turns", type=Path, metavar="LARGE_RUNTIME")
    parser.add_argument("small", type=Path)
    args = parser.parse_args()
    large = args.recover_and_stop_two_turns
    try:
        trial(args.small.resolve(), large.resolve() if large else None)
    except Inconclusive as exc:
        print(f"INCONCLUSIVE: {exc}")
        raise SystemExit(4)
