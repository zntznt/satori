"""Fresh decision to pending assignment; no inference, scheduler or runtime."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import time
import unittest

import revision_policy


class Pending(unittest.TestCase):
    setUp = revision_policy.Policy.setUp
    call = revision_policy.Policy.call
    session = revision_policy.Policy.session
    history = revision_policy.Policy.history
    inventory = revision_policy.Policy.inventory
    prepare = revision_policy.Policy.prepare
    collect = revision_policy.Policy.collect
    start = revision_policy.Policy.start
    progress = revision_policy.Policy.progress
    policy = revision_policy.Policy.policy
    preview = revision_policy.Policy.preview
    bind = revision_policy.Policy.bind

    def request(self, text="Needs to be clearer"):
        return self.call("preview-intervention", self.store, "draft", "request_changes", text)["receipt"]

    def confirm(self, receipt, code=0):
        return self.call("intervene", self.store, "draft", "request_changes",
                         receipt["action"]["text"], receipt["token"], code=code)

    def row(self):
        row, = self.call("situations", self.store)
        return row

    def test_one_durable_assignment(self):
        policy = self.bind()
        request = self.request()
        self.assertEqual(request["intent"]["policy"]["token"], policy)
        self.assertIn("Maximum attempts: 2", request["action"]["effect"])
        self.assertIsNone(self.row().get("progress"))
        self.assertEqual(self.confirm(request)["status"], "recorded")
        before = self.history()
        self.assertEqual(self.confirm(request)["status"], "already_recorded")
        self.assertEqual(before, self.history())
        row = self.row()
        self.assertEqual(row["attention"], "answered")
        p = row["progress"]
        self.assertEqual((p["status"], p["attempts_used"], p["attempts_limit"]),
                         ("revision_pending", 0, 2))
        self.assertFalse(p["runnable"])
        self.assertEqual(p["policy"], policy)
        self.assertEqual(self.policy()["status"], "revision_pending")
        brief = self.call("revision-brief", self.store, "draft")
        self.assertEqual(brief["feedback"], request["action"]["text"])
        self.assertEqual(brief["assignment"]["id"], p["assignment"])
        self.assertEqual(brief["request"], p["request"])
        self.assertIn("Revision pending", self.session("s\n1\nh\nq\n"))
        self.session("1\n1\nKeep the original feedback\nyes\nq\n")
        self.assertEqual(self.row()["progress"], p)
        self.assertEqual(self.inventory(), self.before)
        error = self.call("local-copy", self.store, "draft", request["token"], self.tmp / "runtime", code=2)
        self.assertIn("queued work", error["error"])
        self.assertFalse(any((self.store / ".history").glob(".local-copy-*")))

    def test_terminal_preview_and_revocation(self):
        self.file.write_text(json.dumps(dict(self.spec, attempts=["qwen2.5-1.5b"])))
        token = self.bind()
        out = self.session("1\n2\nRevise this\nyes\nq\n")
        self.assertIn("Queue one revision", out)
        self.assertIn("qwen2.5-1.5b", out)
        self.assertIn(self.end, out)
        self.assertIn("attempts: 0/1", out)
        assignment = self.row()["progress"]["assignment"]
        self.policy("revoke", token)
        row = self.row()
        self.assertEqual(row["progress"]["blocker"], "revoked")
        self.assertEqual(row["progress"]["assignment"], assignment)
        self.assertIn("Policy revoked", self.session("b\n1\nq\n"))

    def test_unbound_and_late_binding(self):
        preview = self.request()
        self.assertIn("No policy", preview["action"]["effect"])
        self.confirm(preview)
        self.assertEqual(self.row()["progress"]["blocker"], "unbound")
        self.assertEqual(self.row()["progress"]["assignment"], "")
        self.policy(self.file, self.end, code=2)

    def test_changed_binding_invalidates_preview(self):
        old = self.request()
        token = self.bind()
        self.confirm(old, code=2)
        current = self.request()
        self.policy("revoke", token)
        self.confirm(current, code=2)
        self.assertEqual(len(self.history()), 1)
        self.assertEqual(self.request()["intent"]["blocker"], "revoked")

    def test_expiry_and_missing_binding(self):
        self.end = str(int(time.time()) + 4)
        self.bind()
        self.confirm(self.request())
        path = self.store / ".history/.policy-draft.json"
        path.rename(self.tmp / "away")
        self.assertEqual(self.row()["progress"]["blocker"], "policy")
        (self.tmp / "away").rename(path)
        self.target.write_text(self.source + "// change\n")
        self.assertEqual(self.row()["progress"]["blocker"], "source")
        self.target.write_text(self.source)
        time.sleep(max(0, int(self.end) - time.time() + .05))
        self.assertEqual(self.row()["progress"]["blocker"], "expired")

    def test_unsupported_feedback(self):
        self.bind()
        receipt = self.request("x" * 257)
        self.assertEqual(receipt["intent"]["blocker"], "unsupported")
        self.confirm(receipt)
        self.assertEqual(self.row()["progress"]["status"], "blocked")

    def test_race(self):
        self.bind()
        receipt = self.request()
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(self.confirm, [receipt, receipt]))
        self.assertCountEqual([r["status"] for r in replies], ["recorded", "already_recorded"])
        self.assertEqual(len(self.history()), 2)
        self.assertEqual(self.row()["progress"]["request"], receipt["token"])

    def test_legacy_does_not_queue_even_with_policy(self):
        self.bind()
        # Reconstruct an old canonical decision in this disposable journal.
        a = self.request()["action"]
        a.update(version="owner-intervention-v1", effect="Record requested changes locally. No worker will be contacted.")
        def encode(data):
            return json.dumps(data, separators=(",", ":")).encode()
        record = dict(token=sha256(encode(a)).hexdigest(), action=a)
        path = self.store / ".history/draft/2.json"
        path.write_bytes(encode(record))
        self.assertEqual(self.history()[-1], record)
        self.assertIsNone(self.row().get("progress"))
        self.assertEqual(self.policy()["status"], "closed")

    def test_tamper(self):
        self.bind()
        self.confirm(self.request())
        path = self.store / ".history/draft/2.json"
        path.write_bytes(path.read_bytes().replace(b"Needs to be clearer", b"New request"))
        self.call("situations", self.store, code=2)


if __name__ == "__main__":
    unittest.main()
