"""Opt-in Codeboy test: transient user service, private fake peer, no provider."""
import json
import os
import subprocess as sp
import time
import unittest

import work_batch


class Background(unittest.TestCase):
    def setUp(self):
        f = self.batch = work_batch.Batch()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.p = p = f.p
        p.env["XDG_RUNTIME_DIR"] = os.environ["XDG_RUNTIME_DIR"]
        # Keep the first fake worker behind a gate until the workspace exits.
        f.box.write_text(f.box.read_text().replace('exec "$HOME/first"', '''
touch "$HOME/entered"
for i in $(seq 1 150); do
    if test -f "$HOME/go"; then exec "$HOME/first" "$@"; fi
    sleep 0.1
done
exit 1'''))
        self.probe = p.tmp / "scripts/codex-capacity"
        self.capacity("")
        self.lines = f.args.replace("start 2", "detach 2")

    def capacity(self, prefix):
        checks = dict.fromkeys(["fleet", "quota", "memory", "job_storage", "pressure"], "pass")
        self.probe.write_text("#!/bin/sh\n" + prefix + "\necho '" + json.dumps(checks) + "'\n")

    def hold(self, name="pressure", when="true"):
        checks = dict.fromkeys(["fleet", "quota", "memory", "job_storage", "pressure"], "pass")
        checks[name] = "hold"
        self.capacity(f"if {when}; then echo '{json.dumps(checks)}'; exit 75; fi")

    def launch_waiting(self):
        p = self.p
        out = p.drive(self.lines)
        self.assertIn("Handed to the user service manager", out[-1400:])
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "capacity-wait-0.json")
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse((p.job / "coding-consent.json").exists())
        self.assertFalse(p.wire.exists())

    def test_pressure_recovers_before_first_reservation(self):
        self.hold(when='test ! -f "$HOME/recovered"')
        self.launch_waiting()
        self.assertIn("pressure hold before reservation", self.p.drive("q\n"))
        (self.p.tmp / "recovered").touch()
        self.wait(self.p.tmp / "entered")
        self.assertTrue((self.dir / "capacity-clear-0.json").exists())
        rows = self.release()
        self.assertEqual([r["status"] for r in rows], ["unchecked", "unchecked"])
        self.assertEqual((self.p.tmp / "previous").read_bytes().count(b'"method":"turn/start"'), 1)
        self.assertIn("1 finished", self.p.drive("q\n"))

    def test_changed_route_while_waiting(self):
        self.hold(when='test ! -f "$HOME/recovered"')
        self.launch_waiting()
        path = self.p.saved / ".codex.json"
        route = json.loads(path.read_text())
        route["model"] = "unexpected"
        path.write_text(json.dumps(route))
        (self.p.tmp / "recovered").touch()
        self.wait(self.dir / "finished.json")
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse(self.p.wire.exists())
        self.assertIn("launch configuration changed", self.p.drive("q\n"))

    def test_policy_veto_after_reservation_is_reported(self):
        p = self.p
        (p.saved / ".routing.json").write_text(json.dumps(dict(
            version="workspace-routing-v1", stop_at_percent=70,
            routes=[dict(provider="codex", model=p.model, capabilities=["edit"], jobs=[])])))
        self.hold("quota", 'test -f "$HOME"/"owner workspace.batches"/*/attempt-0.json')
        p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "finished.json")
        self.assertIn("quota held or unavailable after reservation", p.drive("q\n"))
        self.assertEqual(p.call("batch-status", p.store, self.dir.name)[0]["status"], "held_before_submission")
        self.assertTrue((self.dir / "attempt-0.json").exists())
        self.assertFalse((p.job / "coding-consent.json").exists())
        self.assertFalse(p.wire.exists())

    def test_stop_while_waiting(self):
        self.hold("memory")
        self.launch_waiting()
        self.p.call("batch-stop", self.p.store, self.dir.name)
        self.wait(self.dir / "finished.json")
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse(self.p.wire.exists())

    def test_quota_never_waits(self):
        self.hold("quota")
        self.p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "finished.json")
        self.assertFalse((self.dir / "capacity-wait-0.json").exists())
        self.assertIn("quota held", self.p.drive("q\n"))
        self.assertFalse((self.dir / "attempt-0.json").exists())

    def test_conditional_consumer_wait_rechecks_evidence(self):
        self.hold(when='test "${1##*/}" = summary && test ! -f "$HOME/recovered"')
        self.conditional()
        (self.p.tmp / "go").touch()
        self.wait(self.dir / "capacity-wait-1.json")
        self.assertFalse((self.dir / "attempt-1.json").exists())
        self.batch.rules("changed")
        (self.p.tmp / "recovered").touch()
        self.wait(self.dir / "finished.json")
        self.assertFalse((self.dir / "attempt-1.json").exists())
        self.assertFalse((self.p.tmp / "previous").exists())

    def test_post_reservation_hold_is_not_retried(self):
        self.hold(when='test -f "$1/coding-consent.json"')
        self.p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "finished.json")
        self.assertTrue((self.dir / "attempt-0.json").exists())
        self.assertFalse((self.dir / "attempt-1.json").exists())
        self.assertFalse(self.p.wire.exists())
        self.assertIn("pre-claim capacity or quota held", self.p.drive("j\nlabel\nq\n"))

    def test_interactive_hold_and_changed_packet(self):
        self.hold(when='test -f "$1/coding-consent.json"')
        p = self.p
        out = p.drive(p.submit + "q\n")
        self.assertIn("Inference not started", out)
        self.assertFalse(p.wire.exists())
        packet = p.job / "packet.json"
        packet.write_bytes(packet.read_bytes() + b" ")
        self.assertNotIn("Inference not started", p.drive(f"l\n{p.job}\nq\n"))

    def test_wait_disabled_still_probes(self):
        (self.p.saved / ".capacity-wait.json").write_text("0")
        self.hold()
        self.p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "finished.json")
        self.assertIn("waiting disabled", self.p.drive("q\n"))
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse(self.p.wire.exists())

    def test_invalid_wait_never_launches(self):
        (self.p.saved / ".capacity-wait.json").write_text("61")
        self.assertIn("Invalid .capacity-wait.json", self.p.drive(self.lines))
        self.assertFalse(self.p.wire.exists())

    def test_after_claim_is_not_reported_as_preclaim(self):
        self.hold(when='test "${4:-}" = boundary')
        self.start()
        rows = self.release()
        self.assertEqual(rows[0]["status"], "inspect")
        self.assertTrue((self.p.job / "coding-guard.json").exists())
        self.assertFalse((self.p.job / "launch-hold.json").exists())
        self.assertNotIn("Held before submission", self.p.drive("j\nlabel\nq\n"))

    def test_held_consumer_reopens_without_implying_transfer(self):
        self.hold(when='test "$1" = "$HOME/owner workspace.jobs/summary/job" && test -f "$1/coding-consent.json"')
        self.conditional()
        rows = self.release()
        self.assertEqual([r["status"] for r in rows], ["passed", "held_before_submission"])
        out = self.p.drive("m\nstudy\nh\n1\nq\n")
        self.assertIn("Reference not sent", out)
        self.assertNotIn("Resolve uncertain delivery", out)
        self.assertFalse((self.p.tmp / "previous").exists())

    def test_diagnostic_reopen_evidence_and_spent_consent(self):
        p = self.p
        report = dict(version="capacity-v1", consent="DIGEST", fleet="pass", quota="pass",
                      memory="pass", job_storage="pass", pressure="hold", used_bp=1150,
                      limit_bp=8200, available_mib=7000, min_available_mib=1, free_mib=4096,
                      min_free_mib=1, pressure_bp=721, max_pressure_bp=500)
        self.capacity('if test -f "$1/coding-consent.json"; then\n' +
                      "echo '" + json.dumps(report) + "'" +
                      ' | sed "s/DIGEST/$3/" > "$1/capacity-detail.json"\nexit 75\nfi')
        p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "finished.json")
        def status():
            return p.call("batch-status", p.store, self.dir.name)[0]["status"]
        self.assertEqual(status(), "held_before_submission")
        for keys in ["j\nlabel\nq\n", f"l\n{p.job}\nq\n"]:
            out = p.drive(keys)
            self.assertIn("7.21%", out)
            self.assertIn("below 5.00%", out)
            self.assertNotIn("submission unconfirmed", out)
        note = p.job / "launch-hold.json"
        digest = json.loads(note.read_bytes())["consent"]
        p.call("live-claim", p.job, digest, p.model, p.tool, p.workspace, code=2)
        self.assertFalse(p.wire.exists())
        self.assertFalse((p.job / "coding-guard.json").exists())
        (p.job / "capacity-detail.json").write_text('{"pressure":"PRIVATE"}')
        out = p.drive("j\nlabel\nq\n")
        self.assertIn("Specific check unavailable", out)
        self.assertNotIn("PRIVATE", out)
        (p.job / "live-claim.json").write_text('"contradiction"')
        self.assertEqual(status(), "inspect")
        (p.job / "live-claim.json").unlink()
        note.write_text('"pre-claim capacity or quota held"')
        self.assertEqual(status(), "inspect")
        self.assertIn("submission unconfirmed", p.drive("j\nlabel\nq\n"))

    def wait(self, path):
        for _ in range(240):
            if path.exists():
                return
            time.sleep(0.1)
        self.fail(f"timed out waiting for {path.name}")

    def start(self, first="label"):
        out = self.p.drive(self.lines)
        self.dir, = self.batch.batch.iterdir()
        self.assertIn("Handed to the user service manager", out[-1200:])
        self.wait(self.p.tmp / "entered")
        self.assertFalse((self.dir / "finished.json").exists())
        self.assertFalse(self.p.wire.exists())
        row, = self.p.call("batches", self.p.store)
        self.assertEqual(row["key"], self.dir.name)
        self.assertEqual(row["jobs"], [first, "other"])
        self.assertIn("claimed", row["status"])
        self.assertIn("Background | service active", self.p.drive("q\n"))

    def release(self):
        (self.p.tmp / "go").touch()
        self.wait(self.dir / "finished.json")
        return self.p.call("batch-status", self.p.store, self.dir.name)

    def conditional(self):
        p = self.p
        self.batch.rules("export const")
        folder = p.tmp / "owner workspace.schedules"
        folder.mkdir(mode=0o700)
        (folder / "study.json").write_text(json.dumps(dict(version="work-schedule-v1", jobs=[
            dict(id="label", gate="text", after=[])])))
        wrapper = self.batch.box.read_text()
        p.fake_peer("ok", "summary", "export const example", "SATORI_OUTPUT")
        self.batch.box.replace(p.tmp / "second")
        self.batch.box.write_text(wrapper)
        self.batch.box.chmod(0o700)
        out = p.drive("m\nstudy\nk\nlabel\nsummary\nPurpose\nConstraints\nAcceptance\n1024\n10\n"
                      "transfer label summary\nallow label\ndetach 2\nq\n")
        self.assertIn("Handed to the user service manager", out, out[-1200:])
        self.dir, = self.batch.batch.iterdir()
        self.wait(p.tmp / "entered")

    def test_stop_conditional_transfer(self):
        self.conditional()
        self.assertIn("Stop recorded", self.p.drive("m\nstudy\nh\n1\ns\nstop\nq\n"))
        self.assertEqual([r["status"] for r in self.release()], ["passed", "not_started"])
        self.assertFalse((self.dir / "attempt-1.json").exists())

    def test_detached_transfer(self):
        self.conditional()
        self.assertEqual([r["status"] for r in self.release()], ["passed", "passed"])
        self.assertIn("Consumer result recorded", self.p.drive("m\nstudy\nh\n1\nq\n"))

    def test_detached_recovery_unblocks_preapproved_job(self):
        p = self.p
        self.lines = self.batch.prepared_successor().replace("start 2", "detach 2")
        folder = p.tmp / "owner workspace.schedules"
        folder.mkdir(mode=0o700)
        (folder / "study.json").write_text(json.dumps(dict(version="work-schedule-v1", jobs=[
            dict(id="label", gate="text", after=[]), dict(id="other", gate="keep", after=["label"])])))
        self.start("label-next")
        self.assertFalse((self.batch.other / "coding-consent.json").exists())
        rows = self.release()
        self.assertEqual([r["status"] for r in rows], ["passed", "unchecked"])
        self.assertTrue((p.store / "other.json").exists())

    def scheduled(self, seconds):
        out = self.p.drive(self.lines.replace("\n10\n", f"\n120 {seconds}\n"))
        self.assertIn("Handed to the user service manager", out, out[-1300:])
        self.dir, = self.batch.batch.iterdir()
        self.wait(self.dir / "scheduled.json")
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse((self.p.job / "coding-consent.json").exists())
        self.assertFalse(self.p.wire.exists())

    def test_delayed_dispatch(self):
        self.scheduled(5)
        self.wait(self.p.tmp / "entered")
        status = self.release()
        self.assertEqual([r["status"] for r in status], ["unchecked", "unchecked"])
        window = json.loads((self.dir / "scheduled.json").read_bytes())
        consent = json.loads((self.p.job / "coding-consent.json").read_bytes())
        self.assertGreaterEqual(consent["approved_at"], window["not_before"])
        self.assertLessEqual(consent["terms"]["expires"] - consent["approved_at"], 600)

    def test_cancel_before_start(self):
        self.scheduled(30)
        self.p.call("batch-stop", self.p.store, self.dir.name)
        self.wait(self.dir / "finished.json")
        self.assertFalse((self.dir / "attempt-0.json").exists())
        self.assertFalse(self.p.wire.exists())

    def test_live_backlog_limits_detached_attempts(self):
        p = self.p
        folder = p.tmp / "owner workspace.schedules"
        folder.mkdir(mode=0o700)
        (folder / "queue.json").write_text(json.dumps(dict(version="work-schedule-v1", jobs=[
            dict(id=name, gate="keep", after=[]) for name in ("label", "other")])))
        self.lines = self.lines.replace("label other", "@queue 1").replace("detach 2", "detach 1")
        self.start()
        rows = self.release()
        self.assertEqual([r["status"] for r in rows], ["unchecked", "not_started"])
        self.assertFalse((self.batch.other / "coding-consent.json").exists())

    def test_after_exit_and_no_replay(self):
        self.start()
        status = self.release()
        self.assertEqual([x["status"] for x in status], ["unchecked", "unchecked"])
        self.assertTrue(json.loads((self.dir / "finished.json").read_bytes()))
        p = self.p
        self.assertEqual(p.call("batches", p.store)[0]["status"], "finished")
        view = p.drive("g\nr\nb\ns\nq\n")
        self.assertEqual(view.count("SATORI  /  Background job results"), 2)
        self.assertIn("Owner workspace  /  Answered", view)
        self.assertIn("Background: 1 finished", view)
        self.assertIn("label | unchecked", view)
        self.assertIn("other | unchecked", view)
        self.assertIn("2 need review [N]", view.split("Owner workspace  /  Answered")[-1])
        pin = json.loads((self.dir / "background.json").read_bytes())
        r = sp.run([p.release, "batch-worker", p.store, self.dir.name, pin], env=p.env, timeout=5)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(len(p.call("briefing", p.store)), 2)

    def test_routing_change_holds_unreserved_sibling(self):
        p = self.p
        policy = p.saved / ".routing.json"
        policy.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=70,
            routes=[dict(provider="codex", model=p.model, capabilities=["edit"], jobs=[])])))
        (p.tmp / "scripts/codex-capacity").write_text("""#!/bin/sh
echo '{"fleet":"pass","quota":"pass","memory":"pass","job_storage":"pass","pressure":"pass"}'
""")
        self.start()
        policy.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=70, routes=[])))
        status = self.release()
        self.assertEqual([x["status"] for x in status], ["unchecked", "not_started"])
        self.assertFalse((self.batch.other / "coding-consent.json").exists())

    def test_detached_adaptive_handoff(self):
        self.batch.interrupt_first()
        self.lines = self.lines.replace("stop", "adaptive")
        self.start()
        rows = self.release()
        self.assertEqual([r["status"] for r in rows], ["handoff_prepared", "unchecked"])
        self.assertTrue((self.p.saved / "label-next/checkpoint.json").exists())
        self.assertFalse((self.p.saved / "label-next/job/coding-consent.json").exists())
        self.assertTrue((self.p.store / "other.json").exists())

    def test_cooperative_stop(self):
        self.start()
        p = self.p
        for _ in range(2):
            self.assertEqual(p.call("batch-stop", p.store, self.dir.name)["status"], "stop_requested")
        status = self.release()
        self.assertEqual([x["status"] for x in status], ["unchecked", "not_started"])
        self.assertFalse((self.batch.other / "coding-consent.json").exists())
        self.assertFalse(json.loads((self.dir / "finished.json").read_bytes()))


if __name__ == "__main__":
    unittest.main()
