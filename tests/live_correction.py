"""Opt-in, disposable two-model owner trial. Never execute the proposed edit."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time

import correction
import dispatch


def snapshot(root):
    return {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*.json") if p.is_file()}


def evidence(root):
    for i, attempt in enumerate([root, root / "correction"], 1):
        if not attempt.exists():
            continue
        record = {"attempt": i}
        for name in ["claim", "response", "result", "evaluation"]:
            path = attempt / (name + ".json")
            if path.is_file():
                record[name] = json.loads(path.read_bytes())
        print(json.dumps(record), flush=True)


def trial(small, large, recovery):
    c = correction.Correction("test_first_pass")
    root = None
    started = time.monotonic()
    try:
        c.setUp()
        c.bind()
        c.grant(c.grant()["token"])
        missing = c.tmp / "unavailable"
        cmd = [dispatch.CLI, "work", "controller", c.store, "draft", small, "30",
               missing if recovery else large, "--json"]
        feedback = ("Tell me why the list is empty and how to get my reviews back"
                    if recovery else "Needs to be clearer")
        with subprocess.Popen(cmd, cwd=c.tmp, env={}, start_new_session=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as worker:
            time.sleep(.5)
            c.assertIsNone(worker.poll())
            c.assertIsNone(c.row().get("progress"))
            owner = c.session(f"1\n2\n{feedback}\nyes\nq\n")
            c.assertIn("up to two local turns", owner)
            history = c.history()
            receipt = history[-1]
            c.assertEqual(receipt["action"]["version"], "owner-intervention-v5")
            root = c.store / ".history" / (".turn-" + receipt["token"])
            print(json.dumps(dict(owner="closed", feedback=feedback, recovery=recovery)), flush=True)
            output, errors = worker.communicate(timeout=225)
        print(output[:1500].decode(), flush=True)
        if recovery:
            c.assertEqual(worker.returncode, 2, errors[:250])
            c.assertIn("unverified", json.loads(output)["error"])
            progress = c.row()["progress"]
            execution = c.row()["execution"]
            c.assertEqual((execution["controller"], execution["issue"]), ("stopped", "runtime_unverified"))
            c.assertIn("Cannot verify qwen2.5-1.5b", c.session("b\n1\nq\n"))
            c.assertEqual((progress["status"], progress["attempts_used"]), ("correction_pending", 1))
            c.assertFalse((root / "correction").exists())
            before = snapshot(root)
            # First runtime deliberately absent: restart must use saved evidence.
            run = subprocess.run([*cmd[:5], c.tmp / "absent-first", "0", large, "--json"],
                                 cwd=c.tmp, env={}, capture_output=True, timeout=115)
            output, errors, code = run.stdout, run.stderr, run.returncode
            print(output[:1500].decode(), flush=True)
            after = snapshot(root)
            c.assertTrue(all(after.get(k) == v for k, v in before.items()))
        else:
            code = worker.returncode
        c.assertIn(code, (0, 3), errors[:250])
        first = json.loads((root / "evaluation.json").read_bytes())
        c.assertEqual(first["verdict"], "correctable")
        second = root / "correction"
        claim = json.loads((second / "claim.json").read_bytes())
        c.assertEqual(claim["evaluation"], sha256((root / "evaluation.json").read_bytes()).hexdigest())
        prior = json.loads((root / "response.json").read_bytes()).removesuffix(" [end of text]")
        c.assertEqual(claim["previous"], prior)
        final = json.loads((second / "evaluation.json").read_bytes())
        c.assertEqual(json.loads(output)["evaluation"], final)
        rows = c.call("situations", c.store)
        progress = rows[0]["progress"]
        c.assertEqual(progress["attempts_used"], 2)
        c.assertEqual(rows[0]["attention"], "answered")
        c.assertEqual(c.history(), history)
        c.assertEqual(c.inventory(), c.before)
        c.assertEqual(c.target.read_text(), c.source)
        if code == 0:
            c.assertEqual(len(rows), 2)
            child = rows[1]["id"]
            c.assertEqual(child, "rev-" + receipt["token"])
            c.assertEqual(rows[1]["attention"], "needs_review")
            c.assertEqual(progress["status"], "published")
            c.assertEqual(final["verdict"], "reviewable")
            answer = json.loads((second / "response.json").read_bytes()).removesuffix(" [end of text]")
            view = c.call("situation", c.store, child)["decision"]
            c.assertEqual(view["change"]["after"], view["change"]["before"].replace(c.old, answer))
            c.assertFalse(view["review"]["authorized"] or view["review"]["verified"])
            c.assertEqual(c.call("revision-policy", c.store, child)["status"], "unbound")
            reopened = c.session("n\n1\nv\ne\nq\n")
            c.assertIn(answer, reopened)
            c.assertIn("attempt 2", reopened)
            c.assertIn("Local controller", reopened)
            # Simulate interruption immediately before the final atomic rename.
            # Only this disposable registry changes; retain both real turns.
            registration = c.store / (child + ".json")
            prior_registration = registration.read_bytes()
            registration.rename(second / "registration.json")
            c.assertEqual(c.row()["progress"]["status"], "response_ready")
            c.assertEqual(c.resume(0)["review"], child)
            c.assertEqual(registration.read_bytes(), prior_registration)
            c.assertEqual(c.call("situations", c.store), rows)
        else:
            c.assertEqual(len(rows), 1)
            c.assertEqual(progress["status"], "blocked")
            c.assertEqual(progress["blocker"], final["reason"])
            c.assertIn("Correction exhausted", c.session("b\n1\nq\n"))
        before = snapshot(c.store)
        c.assertIn("already claimed", c.resume()["error"])
        c.assertEqual(snapshot(c.store), before)
        print(json.dumps(dict(owner="reopened", status=progress["status"], duplicate="refused",
                              publication_replay=code == 0, elapsed=round(time.monotonic()-started, 2))), flush=True)
    finally:
        if root is not None:
            evidence(root)
        c.doCleanups()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-up-to-two-local-turns", action="store_true", required=True)
    p.add_argument("--recover-between-turns", action="store_true")
    p.add_argument("small", type=Path)
    p.add_argument("large", type=Path)
    args = p.parse_args()
    trial(args.small, args.large, args.recover_between_turns)
