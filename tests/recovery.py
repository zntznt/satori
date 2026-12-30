"""Process-level recovery tests against the compiled Blood CLI."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Recovery(unittest.TestCase):
    def snapshot(self):
        return {p.relative_to(self.work.parent): sha256(p.read_bytes()).digest()
                for d in (self.store, self.work) for p in d.rglob("*") if p.is_file()}

    def missing_advice(self, allowance="unspent"):
        before = self.call("status")
        files = self.snapshot()
        brief = self.call("handoff")
        self.assertEqual(set(brief), {"fixture", "assessment", "history", "allowance", "next_step"})
        self.assertEqual(brief["fixture"], "missing")
        self.assertIsNone(brief["assessment"])
        self.assertEqual(brief["allowance"], allowance)
        self.assertEqual(brief["history"], before["history"])
        self.assertEqual(self.snapshot(), files)
        self.assertEqual(self.call("status"), before)
        return brief["next_step"].lower()

    def assert_no_invitation(self, advice):
        self.assertNotIn("request a step", advice)
        self.assertNotIn("permits a header check", advice)

    def assert_header_option(self, advice):
        # The reader chooses whether to request a generic step, not a probe.
        for phrase in ("if it stays missing", "permits a header check", "eligible",
                       "last attempt", "unusable", "full comparison takes priority",
                       "only if either use is acceptable"):
            self.assertIn(phrase, advice)

    def test_continue_waits_for_primary_in_fresh_processes(self):
        self.assertEqual(self.call("continue")["status"], "unstarted")
        first = self.call("step", "first")["history"]
        # Fallback is allowed, but these successors may only spend on the primary.
        self.assertEqual(self.call("continue")["history"], first)
        with subprocess.Popen(self.cmd("continue", "--wait", "9"), cwd=self.work,
                              stdout=subprocess.PIPE) as a, subprocess.Popen(
                self.cmd("continue", "--wait", "9"), cwd=self.work, stdout=subprocess.PIPE) as b:
            time.sleep(.35)
            self.assertIsNone(a.poll())
            self.assertIsNone(b.poll())
            self.assertEqual(self.call("status")["history"], first)
            self.late.rename(self.fixture)
            for child in (a, b):
                brief = json.loads(child.communicate(timeout=6)[0])
                self.assertEqual(child.returncode, 0)
                self.assertEqual(brief["history"]["claims"][1]["task"], "compare")
                self.assertEqual(brief["history"]["remaining"], 0)
                self.assertIn("exports differ", brief["next_step"])
                self.assertIn("does not explain", brief["next_step"])
                self.assertEqual(brief["assessment"]["status"], "incomplete")
        before = self.snapshot()
        self.assertEqual(self.call("continue"), brief)
        self.assertEqual(self.snapshot(), before)

    def test_continue_reports_unresolved_criteria(self):
        packet = json.loads(self.packet.read_text())
        packet["packet"]["agreement"]["criteria"].append(
            dict(id="cause", source="trace", independent=True))
        packet["packet"]["evidence"] = []
        packet["packet"]["agreement"]["criteria"] = [
            c for c in packet["packet"]["agreement"]["criteria"] if c["id"] != "schema"]
        self.packet.write_text(json.dumps(packet))
        self.save(packet_sha256=sha256(self.packet.read_bytes()).hexdigest())
        self.call("step", "first")
        self.late.rename(self.fixture)
        brief = self.call("continue")
        self.assertIn("cause (trace): missing", brief["next_step"])
        self.assertIn("not another byte comparison", brief["next_step"])
        self.assertIsNone(brief["assessment"]["receipt"])

    def test_continue_cannot_refund_fallback_or_lost_result(self):
        self.call("step", "first")
        self.call("step", "fallback")
        self.late.rename(self.fixture)
        before = self.snapshot()
        brief = self.call("continue")
        self.assertIn("authorize a new comparison", brief["next_step"])
        self.assertEqual(self.snapshot(), before)
        (self.store / "result-2.json").unlink()
        before = self.snapshot()
        self.assertEqual(self.call("continue")["status"], "reconcile")
        self.assertEqual(self.snapshot(), before)

    def test_continue_wait_controls_and_drift(self):
        self.call("step", "first")
        ledger = self.ledger()
        self.call("continue", "--wait", "-1", code=2)
        self.call("continue", "--wait", code=2)
        self.assertEqual(self.call("continue", "--wait", "1")["status"], "timeout")
        self.fixture.write_bytes(b"wrong")
        self.assertEqual(self.call("continue")["status"], "hold")
        self.late.replace(self.fixture)
        (self.store / "paused").touch()
        self.assertEqual(self.call("continue")["allowance"], "paused")
        (self.store / "paused").unlink()
        (self.work / "candidate.csv").write_bytes(b"drift")
        self.assertEqual(self.call("continue")["status"], "hold")
        self.assertEqual(self.ledger(), ledger)

    def test_permission_contrast(self):
        advice = {}
        for allowed in (True, False):
            self.store = self.work.parent / f"grant-{allowed}"
            self.store.mkdir(mode=0o700)
            self.save(allow_header_check=allowed)
            first = self.call("step", "first")["history"]
            self.assertEqual(first["remaining"], 1)
            self.assertEqual(first["results"][0]["finding"], "missing fixture")
            advice[allowed] = self.missing_advice()
            fresh = self.call("step", "second")
            if allowed:
                self.assertEqual(fresh["status"], "recorded")
                self.assertEqual(fresh["history"]["claims"][1]["task"], "headers")
            else:
                self.assertEqual(fresh["status"], "blocked")
                self.assertEqual(fresh["history"], first)
        self.assertNotEqual(advice[True], advice[False],
                            "Opposite header permissions lead to different steps but identical advice")
        self.assert_header_option(advice[True])
        self.assertIn("does not permit a header check", advice[False])
        self.assert_no_invitation(advice[False])

    def test_before_first_attempt(self):
        advice = self.missing_advice()
        self.assertIn("first step", advice)
        self.assertIn("cost", advice)
        self.assertIn("missing", advice)
        self.assertNotIn("header", advice)
        self.assert_no_invitation(advice)
        self.assertEqual(self.call("step", "initial")["history"]["claims"][0]["task"], "compare")

    def test_paused_after_missing(self):
        self.call("step", "initial")
        (self.store / "paused").touch()
        advice = self.missing_advice("paused")
        self.assertIn("paused", advice)
        self.assert_no_invitation(advice)

    def test_expiry_after_advice(self):
        deadline = int(time.time()) + 3
        self.save(expires_unix=deadline)
        first = self.call("step", "initial")["history"]
        self.assert_header_option(self.missing_advice())
        delay = deadline - time.time()
        self.assertTrue(0 < delay <= 3, "missed pre-expiry window or wall clock moved")
        time.sleep(delay + 0.05)
        expired = self.call("step", "late")
        self.assertEqual(expired["status"], "expired")
        self.assertEqual(expired["history"], first)
        self.assertFalse((self.store / "claim-2.json").exists())
        advice = self.missing_advice("expired")
        self.assertIn("expired", advice)
        self.assert_no_invitation(advice)

    def test_joined_handoff_never_spends_or_accepts(self):
        self.call("step", "first")
        before = self.snapshot()
        missing = self.call("handoff")
        self.assertEqual(self.call("handoff"), missing)
        self.assertEqual(self.snapshot(), before)
        self.assert_header_option(missing["next_step"].lower())
        self.call("step", "fallback")
        self.late.rename(self.fixture)

        before = self.snapshot()
        brief = self.call("handoff")
        self.assertEqual(self.call("handoff"), brief)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(brief["allowance"], "exhausted")
        self.assertEqual(brief["fixture"], "verified")
        self.assertEqual(brief["next_step"], "Cause unknown. Ask maintainer whether to authorize "
                         "a new comparison on the verified inputs.")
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
            before = self.snapshot()
            brief = self.call("handoff")
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(set(brief), {"status", "history", "next_step"})
            self.assertEqual(brief["status"], "hold")
            self.assert_no_invitation(brief["next_step"].lower())
            self.assertEqual(brief["history"]["remaining"], 1)
            self.assertNotIn("assessment", brief)
            path.write_bytes(original)

    def test_handoff_reconciles_before_suggesting_work(self):
        target = self.work / "candidate.csv"
        target.rename(self.work / "other")
        self.call("step", "lost", code=2)
        brief = self.call("handoff")
        self.assertEqual(set(brief), {"status", "history", "next_step"})
        self.assertEqual(brief["status"], "reconcile")
        self.assertEqual(brief["history"]["results"], [])
        self.assert_no_invitation(brief["next_step"].lower())

    def test_no_fallback_advice_without_budget(self):
        self.save(attempts=1)
        r = self.call("step", "only")
        self.assertEqual(r["status"], "exhausted")
        self.assertEqual(r["history"]["results"][0]["finding"], "missing fixture")
        self.assertEqual(self.call("status")["status"], r["status"])
        advice = self.missing_advice("exhausted")
        self.assertIn("no attempts remain", advice)
        self.assert_no_invitation(advice)

    def test_unavailable_header(self):
        for index, content in enumerate([b"", b"\xff", b"\n1,Alpha"]):
            self.store = self.work.parent / f"run-{index}"
            self.store.mkdir(mode=0o700)
            (self.work / "candidate.csv").write_bytes(content)
            self.plan["inputs"]["candidate"] = sha256(content).hexdigest()
            self.save()
            self.call("step", "initial")
            self.assert_header_option(self.missing_advice())
            second = self.call("step", "second")
            self.assertEqual(second["history"]["remaining"], 0)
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

    def ledger(self):
        return {p.name: p.read_bytes() for p in self.store.iterdir()}

    def assert_wrong_return(self, first):
        before = self.ledger()
        reply = self.call("step", "return")
        self.assertEqual(reply["status"], "hold", reply)
        self.assertEqual(set(reply), {"status", "history", "next_step"})
        self.assertIn("fixture", reply["next_step"].lower())
        self.assertRegex(reply["next_step"].lower(), "match|differ|changed|wrong")
        self.assertEqual(reply["history"], first)
        self.assertEqual(self.ledger(), before)
        self.assertEqual(self.call("status")["history"], first)

    def test_initial_drift_still_charged(self):
        self.fixture.write_bytes(self.late.read_bytes() + b" ")
        first = self.call("step", "first")["history"]
        self.assertEqual(first["remaining"], 1)
        self.assertEqual([c["task"] for c in first["claims"]], ["compare"])
        self.assertEqual([r["finding"] for r in first["results"]], ["input changed"])
        self.assertEqual(self.call("step", "again")["status"], "stopped")

    def test_wrong_return_holds(self):
        for prior_handoff in (False, True):
            with self.subTest(prior_handoff=prior_handoff):
                self.store = self.work.parent / f"run-{prior_handoff}"
                self.store.mkdir(mode=0o700)
                self.save()
                self.fixture.unlink(missing_ok=True)
                first = self.call("step", "first")["history"]
                self.assertEqual(first["remaining"], 1)
                self.assertEqual([c["task"] for c in first["claims"]], ["compare"])
                self.assertEqual([r["finding"] for r in first["results"]], ["missing fixture"])
                self.fixture.write_bytes(self.late.read_bytes() + b" ")
                if prior_handoff:
                    before = self.ledger()
                    brief = self.call("handoff")
                    self.assertEqual(brief["status"], "hold")
                    self.assertEqual(self.call("handoff"), brief)
                    self.assertEqual(self.ledger(), before)
                self.assert_wrong_return(first)

    def test_repair_after_hold(self):
        first = self.call("step", "first")["history"]
        self.fixture.write_bytes(b"wrong")
        self.assertEqual(self.call("handoff")["status"], "hold")
        self.assert_wrong_return(first)
        self.late.replace(self.fixture)
        final = self.call("step", "return")["history"]
        self.assertEqual(final["remaining"], 0)
        self.assertEqual(final["claims"][1]["task"], "compare")
        self.assertEqual(final["results"][1]["finding"], "exports differ")
        self.assertEqual(self.call("status")["history"], final)

    def test_unsafe_return_never_spends(self):
        first = self.call("step", "first")["history"]
        before = self.ledger()
        for kind in ("link", "dangling", "directory", "fifo", "oversized", "unreadable"):
            with self.subTest(kind=kind):
                if kind == "link":
                    self.fixture.symlink_to(self.late)
                elif kind == "dangling":
                    self.fixture.symlink_to("absent")
                elif kind == "directory":
                    self.fixture.mkdir()
                elif kind == "fifo":
                    os.mkfifo(self.fixture)
                elif kind == "oversized":
                    with self.fixture.open("wb") as f:
                        f.truncate(8388609)
                else:
                    self.fixture.write_bytes(self.late.read_bytes())
                    self.fixture.chmod(0)
                try:
                    if kind == "unreadable":
                        if os.geteuid() == 0:
                            self.skipTest("permission control requires unprivileged execution")
                        with self.assertRaises(PermissionError):
                            self.fixture.read_bytes()
                    error = self.call("step", "unsafe", code=2)
                    self.assertIn("I/O error", error["error"])
                    self.assertEqual(self.ledger(), before)
                    self.assertEqual(self.call("status")["history"], first)
                finally:
                    if kind == "directory":
                        self.fixture.rmdir()
                    else:
                        self.fixture.unlink()

    def test_fixture_before_failed_export(self):
        first = self.call("step", "first")["history"]
        self.fixture.write_bytes(b"wrong")
        (self.work / "candidate.csv").unlink()
        self.assert_wrong_return(first)
        self.late.replace(self.fixture)
        self.assertIn("I/O error", self.call("step", "return", code=2)["error"])
        self.assertFalse((self.store / "result-2.json").exists())
        self.fixture.write_bytes(b"wrong again")
        before = self.ledger()
        for request in ("return", "other"):
            pending = self.call("step", request)
            self.assertEqual(pending["status"], "reconcile")
            h = pending["history"]
            self.assertEqual(h["remaining"], 0)
            self.assertEqual(h["results"], first["results"])
            self.assertEqual(h["claims"][1]["request"], "return")
            self.assertEqual(h["claims"][1]["task"], "compare")
            self.assertEqual(self.ledger(), before)
        resolved = self.call("reconcile", "return")["history"]
        self.assertEqual(resolved["results"][1]["finding"], "interrupted")
        self.assertEqual(self.call("step", "other")["status"], "exhausted")

    def test_rejected_id_after_disappearance(self):
        for allowed in (False, True):
            with self.subTest(allowed=allowed):
                self.store = self.work.parent / f"run-{allowed}"
                self.store.mkdir(mode=0o700)
                self.save(allow_header_check=allowed)
                self.fixture.unlink(missing_ok=True)
                first = self.call("step", "first")["history"]
                self.fixture.write_bytes(b"wrong")
                self.assert_wrong_return(first)
                self.fixture.unlink()
                before = self.ledger()
                reply = self.call("step", "return")
                if not allowed:
                    self.assertEqual(reply["status"], "blocked")
                    self.assertEqual(reply["history"], first)
                    self.assertEqual(self.ledger(), before)
                    continue
                self.assertEqual(reply["status"], "recorded")
                self.assertEqual(reply["history"]["claims"][1]["task"], "headers")
                self.assertEqual(reply["history"]["remaining"], 0)
                self.fixture.symlink_to("absent")
                spent = self.ledger()
                self.assertEqual(self.call("step", "return")["status"], "replay")
                self.assertEqual(self.call("step", "other")["status"], "exhausted")
                self.assertEqual(self.ledger(), spent)

    def test_guards_before_return_check(self):
        self.call("step", "first")
        self.fixture.symlink_to("absent")
        pause = self.store / "paused"
        pause.touch()
        paused = self.ledger()
        self.assertEqual(self.call("step", "first")["status"], "replay")
        self.assertEqual(self.call("step", "other")["status"], "paused")
        self.assertEqual(self.ledger(), paused)
        pause.unlink()
        before = self.ledger()
        self.packet.write_bytes(self.packet.read_bytes() + b" ")
        self.assertIn("packet changed", self.call("step", "other", code=2)["error"])
        self.assertEqual(self.ledger(), before)

    def test_overnight(self):
        first = self.call("step", "initial")
        self.assertEqual(first["status"], "blocked")
        self.assertEqual(self.call("status")["history"], first["history"])
        self.assertEqual(self.call("step", "initial")["status"], "replay")
        self.assert_header_option(self.missing_advice())
        second = self.call("step", "alternative")["history"]
        self.assertEqual(second["results"][0], first["history"]["results"][0])
        self.assertEqual(second["claims"][1]["task"], "headers")
        replay = self.call("step", "alternative")
        self.assertEqual(replay["status"], "replay")
        self.assertEqual(replay["history"], second)
        self.assertEqual([r["finding"] for r in second["results"]],
                         ["missing fixture", "headers differ"])
        self.assertEqual(second["remaining"], 0)
        self.late.rename(self.fixture)
        third = self.call("step", "late")
        self.assertEqual(third["status"], "exhausted")
        self.assertEqual(third["history"], second)
        self.assertFalse((self.store / "claim-3.json").exists())

    def test_restore_after_advice(self):
        self.call("step", "first")
        self.assert_header_option(self.missing_advice())
        self.late.rename(self.fixture)
        result = self.call("step", "second")["history"]
        self.assertEqual(result["claims"][1]["task"], "compare")
        self.assertEqual(result["results"][1]["finding"], "exports differ")

    def test_primary_preempts_fallback(self):
        self.call("step", "first")
        self.late.rename(self.fixture)
        brief = self.call("handoff")
        self.assertEqual(brief["fixture"], "verified")
        self.assertEqual(brief["allowance"], "unspent")
        self.assertEqual(brief["assessment"]["status"], "incomplete")
        self.assertIn("missing evidence", brief["assessment"]["next_step"])
        self.assertIn("Recheck eligibility", brief["next_step"])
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
        self.assert_one_winner("headers")

    def test_race_for_restored_fixture(self):
        self.call("step", "first")
        self.late.rename(self.fixture)
        self.assert_one_winner("compare")

    def assert_one_winner(self, task):

        def start(name):
            return subprocess.Popen(self.cmd("step", name), cwd=self.work,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with start("a") as a, start("b") as b:
            outputs = [p.communicate(timeout=5) for p in (a, b)]
            self.assertEqual((a.returncode, b.returncode), (0, 0), outputs)
            results = [json.loads(out) for out, err in outputs]
            self.assertEqual(sorted(r["status"] for r in results), ["exhausted", "recorded"])
            self.assertEqual(results[0]["history"], results[1]["history"])
            final = self.call("status")["history"]
            self.assertEqual(final, results[0]["history"])
            self.assertEqual(final["remaining"], 0)
            self.assertEqual(final["claims"][1]["task"], task)
            self.assertEqual(len(final["results"]), 2)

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
        advice = self.missing_advice("stopped")
        self.assertIn("stopped", advice)
        self.assert_no_invitation(advice)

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
        advice = self.missing_advice()
        self.assertIn("pending", advice)
        self.assert_no_invitation(advice)
        self.assertEqual(self.call("step", "pending")["status"], "hold")
        data["decision"] = dict(actor="maintainer", choice="accept", packet="0" * 64)
        self.packet.write_text(json.dumps(data))
        self.save(packet_sha256=sha256(self.packet.read_bytes()).hexdigest())
        self.call("step", "vote", code=2)
        self.assertFalse((self.store / "claim-1.json").exists())

    def test_corrupt_history(self):
        self.call("step", "first")
        (self.store / "result-1.json").write_text("{")
        self.call("handoff", code=2)
        self.call("step", "second", code=2)
        self.assertFalse((self.store / "claim-2.json").exists())

    def test_complete_stops_early(self):
        self.late.rename(self.fixture)
        self.call("step", "first")
        self.assertEqual(self.call("step", "repeat")["status"], "stopped")
        self.assertEqual(self.call("status")["history"]["remaining"], 1)


if __name__ == "__main__":
    unittest.main()
