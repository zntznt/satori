"""Offline contract checks; never launches a harness."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Contract(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = shutil.copytree(ROOT / "examples/export", Path(tmp.name) / "packet")
        self.brief = self.call("preview")
        self.proposal = dict(packet=self.brief["packet"], claim="moved",
                             column="id", before=1, after=2)

    def call(self, verb, data=None, code=0):
        p = subprocess.run([ROOT / "satori", verb], cwd=self.work, text=True,
                           input=json.dumps(data), capture_output=True, timeout=4)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_minimal_disclosure(self):
        self.assertEqual(set(self.brief), {"packet", "baseline", "candidate", "instruction"})
        self.assertEqual(self.brief["baseline"], ["id", "name"])
        self.assertEqual(self.brief["candidate"], ["name", "id"])

    def test_supported_is_not_accepted(self):
        before = {p: p.read_bytes() for p in self.work.iterdir()}
        answer = self.call("verify", self.proposal)
        self.assertEqual(answer["status"], "corroborated")
        self.assertEqual(answer["assessment"], "incomplete")
        self.assertEqual(before, {p: p.read_bytes() for p in self.work.iterdir()})

    def test_unsupported_or_self_approved(self):
        for patch in [dict(claim="root-cause"), dict(column="date"), dict(before=0),
                      dict(after=1), dict(after=3), dict(decision="accept"),
                      dict(command="publish"), dict(packet="0" * 64)]:
            with self.subTest(patch=patch):
                self.assertIn("error", self.call("verify", dict(self.proposal, **patch), code=2))

    def test_stale(self):
        (self.work / "fixture.json").write_bytes(b"{}")
        self.assertIn("stale", self.call("verify", self.proposal, code=2)["error"])

    def test_eligibility(self):
        path = self.work / "packet.json"
        data = json.loads(path.read_text())
        data["packet"]["pending"] = True
        path.write_text(json.dumps(data))
        self.call("preview", code=2)
        self.call("verify", self.proposal, code=2)

    def test_preflight_never_grants_authority(self):
        now = int(time.time())
        w = dict(observed=now, reset=now + 600, used_percent=18)
        policy = dict(provider="codex", billing="subscription", paid_fallback=False,
                      isolated=True, tools_disabled=True, supervised=True, cancelled=False,
                      unresolved=False, remaining=1, expires=now + 60, packet=self.brief["packet"],
                      all_windows_reported=True, windows=[w])
        simulated = self.call("preflight", policy)
        self.assertTrue(simulated["policy_passed"])
        self.assertEqual(simulated["status"], "hold")
        for patch in [dict(windows=[]), dict(windows=[w, dict(w, used_percent=85)]),
                      dict(windows=[dict(w, reset=now)]), dict(windows=[dict(w, observed=now-901)]),
                      dict(windows=[dict(w, observed=now+60)]), dict(billing="unknown"),
                      dict(all_windows_reported=False), dict(paid_fallback=True),
                      dict(remaining=0), dict(expires=now), dict(supervised=False),
                      dict(cancelled=True), dict(unresolved=True), dict(isolated=False),
                      dict(tools_disabled=False), dict(provider="other"), dict(packet="a"*64)]:
            with self.subTest(patch=patch):
                result = self.call("preflight", dict(policy, **patch))
                self.assertFalse(result["policy_passed"])
                self.assertEqual(result["status"], "hold")
        self.assertFalse(self.call("preflight", {})["policy_passed"])


if __name__ == "__main__":
    unittest.main()
