"""Process-level recovery tests against the compiled Blood CLI."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Recovery(unittest.TestCase):
    def test_joined_handoff_never_spends_or_accepts(self):
        self.call("step", "first")
        missing = self.call("handoff")
        self.assertEqual(missing["fixture"], "missing")
        self.assertIsNone(missing["assessment"])
        self.call("step", "fallback")
        self.late.rename(self.fixture)

        def snapshot():
            return {p: p.read_bytes() for d in (self.store, self.work) for p in d.iterdir()}

        before = snapshot()
        brief = self.call("handoff")
        self.assertEqual(self.call("handoff"), brief)
        self.assertEqual(snapshot(), before)
        self.assertEqual(brief["allowance"], "exhausted")
        self.assertEqual(brief["fixture"], "verified")
        self.assertIn("authorize a new comparison", brief["next_step"])
        self.assertEqual([r["finding"] for r in brief["history"]["results"]],
                         ["missing fixture", "headers differ"])
        r = brief["assessment"]
        self.assertEqual(r["status"], "incomplete")
        self.assertIsNone(r["receipt"])
        self.assertIn("previous-run: wrong candidate revision", r["excluded"])
        self.assertEqual([f["verdict"] for f in r["findings"]], ["pass", "missing"])

    def test_handoff_holds_on_drift(self):
        self.call("step", "first")
        self.late.rename(self.fixture)
        for name in ["fixture.json", "baseline.csv", "candidate.csv", "packet.json"]:
            path = self.work / name
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            brief = self.call("handoff")
            self.assertEqual(brief["status"], "hold")
            self.assertEqual(brief["history"]["remaining"], 1)
            self.assertNotIn("assessment", brief)
            path.write_bytes(original)

    def test_handoff_reconciles_before_suggesting_work(self):
        target = self.work / "candidate.csv"
        target.rename(self.work / "other")
        self.call("step", "lost", code=2)
        self.assertEqual(self.call("handoff")["status"], "reconcile")

    def test_no_fallback_advice_without_budget(self):
        self.save(attempts=1)
        r = self.call("step", "only")
        self.assertEqual(r["status"], "exhausted")
        self.assertEqual(r["history"]["results"][0]["finding"], "missing fixture")
        self.assertEqual(self.call("status")["status"], r["status"])

    def test_unavailable_header(self):
        for index, content in enumerate([b"", b"\xff", b"\n1,Alpha"]):
            self.store = self.work.parent / f"run-{index}"
            self.store.mkdir(mode=0o700)
            (self.work / "candidate.csv").write_bytes(content)
            self.plan["inputs"]["candidate"] = sha256(content).hexdigest()
            self.save()
            self.call("step", "initial")
            second = self.call("step", "second")
            self.assertEqual(second["history"]["results"][1]["finding"], "header unavailable")

    def test_changed_header(self):
        self.call("step", "initial")
        (self.work / "candidate.csv").write_bytes(b"")
        second = self.call("step", "second")
        self.assertEqual(second["history"]["results"][1]["finding"], "input changed")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.store = root / "run"
        self.store.mkdir(mode=0o700)
        self.work = shutil.copytree(ROOT / "examples/export", root / "packet")
        self.fixture = self.work / "fixture.json"
        self.late = self.fixture.rename(root / "late")
        self.packet = self.work / "packet.json"
        self.plan = json.loads((ROOT / "examples/export-plan.json").read_text())
        self.save(expires_unix=int(time.time()) + 600)

    def save(self, **updates):
        self.plan.update(updates)
        (self.store / "plan.json").write_text(json.dumps(self.plan))

    def cmd(self, verb, *args):
        return [ROOT / "satori", verb, "--run", self.store, *args]

    def call(self, verb, *args, code=0):
        p = subprocess.run(self.cmd(verb, *args), cwd=self.work, capture_output=True,
                           text=True, timeout=5)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        result = json.loads(p.stdout)
        if code:
            self.assertIn("error", result)
        return result

    def test_overnight(self):
        first = self.call("step", "initial")
        self.assertEqual(first["status"], "blocked")
        self.assertEqual(self.call("status")["history"], first["history"])
        self.assertEqual(self.call("step", "initial")["status"], "replay")
        second = self.call("step", "alternative")["history"]
        self.assertEqual([r["finding"] for r in second["results"]],
                         ["missing fixture", "headers differ"])
        self.assertEqual(second["remaining"], 0)
        self.late.rename(self.fixture)
        third = self.call("step", "late")
        self.assertEqual(third["status"], "exhausted")
        self.assertEqual(third["history"], second)
        self.assertFalse((self.store / "claim-3.json").exists())

    def test_primary_preempts_fallback(self):
        self.call("step", "first")
        self.late.rename(self.fixture)
        result = self.call("step", "primary")["history"]
        self.assertEqual(result["claims"][1]["task"], "compare")
        self.assertEqual(result["results"][1]["finding"], "exports differ")

    def test_strict(self):
        self.save(allow_header_check=False)
        self.call("step", "first")
        second = self.call("step", "second")
        self.assertEqual(second["status"], "blocked")
        self.assertEqual(second["history"]["remaining"], 1)

    def test_race_for_final_slot(self):
        self.call("step", "first")

        def start(name):
            return subprocess.Popen(self.cmd("step", name), cwd=self.work,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with start("a") as a, start("b") as b:
            outputs = [p.communicate(timeout=5) for p in (a, b)]
            self.assertEqual((a.returncode, b.returncode), (0, 0), outputs)
            results = [json.loads(out) for out, err in outputs]
            self.assertEqual(sorted(r["status"] for r in results), ["exhausted", "recorded"])
            self.assertEqual(results[0]["history"], results[1]["history"])

    def test_unresolved_read_error(self):
        target = self.work / "candidate.csv"
        saved = target.rename(self.work / "saved")
        self.call("step", "lost", code=2)
        saved.rename(target)
        pending = self.call("step", "other")
        self.assertEqual(pending["status"], "reconcile")
        self.assertEqual(pending["history"]["remaining"], 1)
        self.call("reconcile", "other", code=2)
        result = self.call("reconcile", "lost")
        self.assertEqual(result["history"]["results"][0]["finding"], "interrupted")
        self.assertEqual(self.call("step", "retry")["status"], "stopped")

    def test_authority(self):
        self.save(expires_unix=0)
        self.assertEqual(self.call("step", "expired")["status"], "expired")
        self.save(expires_unix=int(time.time()) + 600)
        pause = self.store / "paused"
        pause.touch()
        self.assertEqual(self.call("step", "wait")["status"], "paused")
        pause.unlink()
        self.assertFalse((self.store / "claim-1.json").exists())
        self.call("step", "one")
        self.save(attempts=1)
        self.call("step", "another", code=2)

    def test_packet_drift(self):
        self.call("step", "initial")
        self.packet.write_bytes(self.packet.read_bytes() + b"\n")
        self.call("step", "changed", code=2)
        self.assertEqual(self.call("status")["history"]["remaining"], 1)

    def test_pending_and_embedded(self):
        data = json.loads(self.packet.read_text())
        data["packet"]["pending"] = True
        self.packet.write_text(json.dumps(data))
        self.save(packet_sha256=sha256(self.packet.read_bytes()).hexdigest())
        self.assertEqual(self.call("step", "pending")["status"], "hold")
        data["decision"] = dict(actor="maintainer", choice="accept", packet="0" * 64)
        self.packet.write_text(json.dumps(data))
        self.save(packet_sha256=sha256(self.packet.read_bytes()).hexdigest())
        self.call("step", "vote", code=2)
        self.assertFalse((self.store / "claim-1.json").exists())

    def test_corrupt_history(self):
        self.call("step", "first")
        (self.store / "result-1.json").write_text("{")
        self.call("step", "second", code=2)
        self.assertFalse((self.store / "claim-2.json").exists())

    def test_complete_stops_early(self):
        self.late.rename(self.fixture)
        self.call("step", "first")
        self.assertEqual(self.call("step", "repeat")["status"], "stopped")
        self.assertEqual(self.call("status")["history"]["remaining"], 1)


if __name__ == "__main__":
    unittest.main()
