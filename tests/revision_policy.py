"""Offline policy admission only. No worker, runtime, or provider."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import time
import unittest

import dispatch
import owner_loop

TEMPLATE = Path(__file__).resolve().parents[1] / "examples/work/revision-local.json"


class Policy(unittest.TestCase):
    call = owner_loop.OwnerLoop.call
    session = owner_loop.OwnerLoop.session
    history = owner_loop.OwnerLoop.history
    inventory = owner_loop.OwnerLoop.inventory
    prepare = owner_loop.OwnerLoop.prepare
    collect = owner_loop.OwnerLoop.collect
    start = owner_loop.OwnerLoop.start
    progress = owner_loop.OwnerLoop.progress

    def setUp(self):
        owner_loop.OwnerLoop.setUp(self)
        self.start()
        self.file = self.tmp / "local.json"
        self.spec = json.loads(TEMPLATE.read_bytes())
        self.file.write_bytes(TEMPLATE.read_bytes())
        self.end = str(int(time.time()) + 900)

    def policy(self, *args, code=0):
        return self.call("revision-policy", self.store, "draft", *args, code=code)

    def preview(self):
        result = self.policy(self.file, self.end)
        self.assertEqual(result["status"], "preview")
        self.assertFalse(result["authorized"] or result["runnable"])
        return result["receipt"]["token"]

    def bind(self):
        token = self.preview()
        self.assertEqual(self.policy(self.file, self.end, token)["status"], "bound")
        return token

    def test_bound_snapshot_no_dispatch(self):
        records = self.history()
        self.assertEqual(self.policy()["status"], "unbound")
        token = self.preview()
        self.assertEqual(self.policy()["status"], "unbound")
        bound = self.policy(self.file, self.end, token)
        self.assertEqual(self.policy(self.file, self.end, token), bound)
        self.assertEqual(bound["receipt"]["binding"]["policy"], self.spec)
        self.assertEqual(bound["receipt"]["binding"]["history"], records[-1]["token"])
        self.file.unlink()
        self.assertEqual(self.policy(), bound)
        self.assertEqual(self.inventory(), self.before)
        self.assertEqual(self.history(), records)
        self.assertFalse(self.attempt.exists())
        self.session("1\n2\nImprove it\nyes\nq\n")
        self.assertEqual(self.policy()["status"], "revision_pending")
        self.assertFalse(self.policy()["runnable"])
        self.assertFalse(any((self.store / ".history").glob(".local-copy-*")))

    def test_refuse_invalid(self):
        for delta in [dict(attempts=[]), dict(attempts=["hosted"]),
                      dict(attempts=self.spec["attempts"][::-1]),
                      dict(attempts=self.spec["attempts"] * 2),
                      dict(actions=["draft", "check", "merge"]),
                      dict(actions=["draft", "return_for_review"]),
                      dict(capability="shell"), dict(version="future"), dict(command="echo")]:
            with self.subTest(delta=delta):
                self.file.write_text(json.dumps(dict(self.spec, **delta)))
                self.policy(self.file, self.end, code=2)
        self.file.write_bytes(TEMPLATE.read_bytes())
        for end in ("0", "1", "01", str(int(time.time()) + 90000)):
            self.policy(self.file, end, code=2)
        self.assertEqual(self.policy()["status"], "unbound")

    def test_template_deadline_and_history_drift(self):
        token = self.preview()
        self.policy(self.file, str(int(self.end) + 1), token, code=2)
        self.file.write_text(json.dumps(dict(self.spec, attempts=["qwen2.5-1.5b"])))
        self.policy(self.file, self.end, token, code=2)
        self.file.write_bytes(TEMPLATE.read_bytes())
        self.session("1\n3\nNew context\nyes\nq\n")
        self.policy(self.file, self.end, token, code=2)
        self.assertNotEqual(self.preview(), token)

    def test_stale_and_revoked(self):
        token = self.bind()
        self.target.write_text(self.source + "// drift\n")
        self.assertEqual(self.policy()["status"], "blocked")
        self.policy("revoke", "0" * 64, code=2)
        self.base.rename(self.tmp / "moved")
        self.assertEqual(self.policy("revoke", token)["status"], "revoked")
        self.assertEqual(self.policy("revoke", token), self.policy())
        self.policy(self.file, self.end, token, code=2)

    def test_reject_answered_or_deferred(self):
        self.session("1\n4\nyes\nq\n")
        self.assertEqual(self.history()[-1]["action"]["kind"], "defer")
        self.policy(self.file, self.end, code=2)
        self.session("1\n1\nyes\n2\nImprove\nyes\nq\n")
        self.assertEqual(self.history()[-1]["action"]["kind"], "request_changes")
        self.policy(self.file, self.end, code=2)

    def test_capability_mismatch(self):
        # A different workspace with an unrelated multi-line proposal.
        other = owner_loop.OwnerLoop("test_owner_returns")
        self.addCleanup(other.doCleanups)
        other.setUp()
        other.start(outside=True)
        self.call("revision-policy", other.store, "draft", self.file, self.end, code=2)

    def test_expiry(self):
        self.end = str(int(time.time()) + 3)
        self.bind()
        time.sleep(max(0, int(self.end) - time.time() + .05))
        self.assertEqual(self.policy()["status"], "expired")

    def test_damage(self):
        self.bind()
        path = self.store / ".history/.policy-draft.json"
        path.write_bytes(path.read_bytes().replace(b"filter-en-v1", b"bogus"))
        self.policy(code=2)

    def test_race(self):
        deadlines = [self.end, str(int(self.end) + 30)]
        tokens = [self.policy(self.file, t)["receipt"]["token"] for t in deadlines]
        def commit(i):
            return subprocess.run([dispatch.CLI, "work", "revision-policy", self.store,
                                   "draft", self.file, deadlines[i], tokens[i], "--json"],
                                  env={}, capture_output=True, timeout=10).returncode
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(list(pool.map(commit, (0, 1))), [0, 2])
        self.assertIn(self.policy()["receipt"]["token"], tokens)


if __name__ == "__main__":
    unittest.main()
