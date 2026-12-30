"""Offline controller gates and durable state projection; no inference here."""
from hashlib import sha256
import fcntl
import json
import os
import unittest
import time

import pending_revision


class Controller(unittest.TestCase):
    setUp = pending_revision.Pending.setUp
    call = pending_revision.Pending.call
    session = pending_revision.Pending.session
    history = pending_revision.Pending.history
    inventory = pending_revision.Pending.inventory
    prepare = pending_revision.Pending.prepare
    collect = pending_revision.Pending.collect
    start = pending_revision.Pending.start
    progress = pending_revision.Pending.progress
    policy = pending_revision.Pending.policy
    preview = pending_revision.Pending.preview
    bind = pending_revision.Pending.bind
    row = pending_revision.Pending.row
    request = pending_revision.Pending.request
    confirm = pending_revision.Pending.confirm

    def arm(self, *args, code=0):
        return self.call("arm-controller", self.store, "draft", *args, code=code)

    def run_once(self, code=2):
        return self.call("controller", self.store, "draft", self.tmp / "missing", "0", code=code)

    def ready(self):
        self.binding = self.bind()
        self.key = self.arm()["token"]
        self.assertNotEqual(self.binding, self.key)
        self.assertEqual(self.arm(self.key)["status"], "armed")

    def test_preview_is_not_authority(self):
        self.arm(code=2)
        token = self.bind()
        self.arm(token, code=2)
        self.assertEqual(self.arm()["status"], "preview")
        self.run_once()
        self.confirm(self.request())
        self.arm(code=2)
        self.run_once()
        self.assertEqual(self.row()["progress"]["attempts_used"], 0)

    def test_changed_preview_and_keep(self):
        self.bind()
        request = self.request()
        self.arm(self.arm()["token"])
        self.confirm(request, code=2)
        self.assertIn("may start immediately", self.request()["action"]["effect"])
        self.session("1\n1\nLooks good\nyes\nq\n")
        self.run_once()
        self.assertIsNone(self.row().get("progress"))

    def test_idle_missing_runtime_and_revocation(self):
        self.ready()
        self.assertEqual(self.run_once(0)["status"], "idle")
        req = self.request()
        self.confirm(req)
        self.assertEqual(req["action"]["version"], "owner-intervention-v3")
        self.assertIn("unverified", self.run_once()["error"])
        self.assertEqual(self.row()["progress"]["attempts_used"], 0)
        self.policy("revoke", self.binding)
        self.run_once()
        self.assertEqual(self.row()["progress"]["blocker"], "revoked")

    def test_crash_boundaries(self):
        self.ready()
        r = self.request()
        self.confirm(r)
        d = self.store / ".history" / (".turn-" + r["token"])
        d.mkdir(mode=0o700)
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")
        self.run_once()
        key = sha256(f"controller-v1:{self.key}:{r['token']}".encode()).hexdigest()
        (d / "claim.json").write_text(json.dumps(key))
        lease = os.open(d, os.O_RDONLY)
        try:
            fcntl.flock(lease, fcntl.LOCK_EX)
            self.assertEqual(self.row()["progress"]["status"], "running")
            self.run_once()
        finally:
            os.close(lease)
        progress = self.row()["progress"]
        self.assertEqual((progress["blocker"], progress["attempts_used"]), ("interrupted", 1))
        self.run_once()
        (d / "result.json").write_text("{}")
        self.assertEqual(self.row()["progress"]["blocker"], "controller_evidence")
        self.run_once()

    def test_insufficient_deadline(self):
        self.end = str(int(time.time()) + 30)
        self.bind()
        self.assertIn("insufficient deadline", self.arm(code=2)["error"])

    def test_wrong_source(self):
        self.ready()
        self.confirm(self.request())
        self.target.write_text(self.source + "// drift\n")
        self.run_once()
        self.assertEqual(self.row()["progress"]["blocker"], "source")


if __name__ == "__main__":
    unittest.main()
