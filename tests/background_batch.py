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
        self.lines = f.args.replace("start 2", "detach 2")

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
