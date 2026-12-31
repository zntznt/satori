"""Sequential owner batches with a fake subscription peer per turn."""
import json
from hashlib import sha256
import unittest

import live_turn


class Batch(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        (p.base / "other.js").write_text("export const other = 'draft';\n")
        self.other = p.saved / "other/job"
        self.assertIn("Saved other.", p.drive(p.create + p.create.replace("label", "other") + "q\n"))
        self.box = p.tmp / "scripts/codex-box"
        self.box.rename(p.tmp / "first")
        p.fake_peer("ok", "other", "second result")
        self.box.rename(p.tmp / "second")
        self.box.write_text("""#!/bin/sh
if test -f "$HOME/wire"; then
    mv "$HOME/wire" "$HOME/previous"
    exec "$HOME/second" "$@"
fi
exec "$HOME/first" "$@"
""")
        self.box.chmod(0o700)
        self.args = "w\nlabel other\nstop\n10\nallow label\nallow other\nstart 2\nq\n"
        self.folder = p.tmp / "owner workspace.checks"
        self.folder.mkdir(mode=0o700)
        self.batch = p.tmp / "owner workspace.batches"

    def prepared_successor(self):
        p = self.p
        wrapper = self.box.read_text()
        p.fake_peer("interrupted")
        p.drive(p.submit + "q\n")
        p.wire.rename(p.tmp / "original-turn")
        p.call("continue", p.store, "label")
        p.fake_peer("ok", "label-next")
        self.box.replace(p.tmp / "first")
        self.box.write_text(wrapper)
        self.box.chmod(0o700)
        self.rules("pending")
        return self.args.replace("label other", "@study+").replace("allow label", "allow label-next")

    def interrupt_first(self, mode="terminal_failed"):
        wrapper = self.box.read_text()
        self.p.fake_peer(mode)
        self.box.replace(self.p.tmp / "first")
        self.box.write_text(wrapper)
        self.box.chmod(0o700)

    def run_policy(self, mode, failure="terminal_failed"):
        self.interrupt_first(failure)
        out = self.p.drive(self.args.replace("stop", mode))
        folder, = self.batch.iterdir()
        rows = self.p.call("batch-status", self.p.store, folder.name)
        self.assertEqual(json.loads((folder / "plan.json").read_text())["mode"], mode)
        self.assertEqual((self.p.tmp / ("previous" if (self.p.tmp / "previous").exists() else "wire")).read_bytes().count(b'"method":"turn/start"'), 1)
        self.assertFalse((self.p.saved / "label-next/job/coding-consent.json").exists())
        return [r["status"] for r in rows], out

    def test_handoff_then_pause(self):
        states, out = self.run_policy("handoff")
        self.assertEqual(states, ["handoff_prepared", "not_started"], out[-1500:])
        self.assertTrue((self.p.saved / "label-next/checkpoint.json").exists())
        self.assertFalse((self.other / "coding-consent.json").exists())

    def test_advance_without_successor(self):
        states, out = self.run_policy("advance")
        self.assertEqual(states, ["closed_without_answer", "unchecked"], out[-1500:])
        self.assertFalse((self.p.saved / "label-next").exists())
        self.assertTrue((self.p.store / "other.json").exists())

    def test_uncertain_stops_adaptive(self):
        states, out = self.run_policy("adaptive", "after_ack")
        self.assertEqual(states, ["inspect", "not_started"], out[-1500:])
        self.assertFalse((self.p.saved / "label-next").exists())
        self.assertFalse((self.other / "coding-consent.json").exists())

    def test_old_continue_never_advances_on_interruption(self):
        states, out = self.run_policy("continue")
        self.assertEqual(states, ["inspect", "not_started"], out[-1500:])
        self.assertFalse((self.p.saved / "label-next").exists())

    def rules(self, text):
        rule = dict(id="marker", metric="occurrences", literal=text, min=1, max=1)
        (self.folder / "label.json").write_text(json.dumps(dict(
            version="text-rules-v1", id="wording", checks=[rule])))

    def test_long_window_issues_only_short_consents(self):
        p = self.p
        out = p.drive(self.args.replace("\n10\n", "\n480\n"))
        self.assertIn("Batch finished", out, out[-1600:])
        folder, = self.batch.iterdir()
        plan = json.loads((folder / "plan.json").read_bytes())
        w = plan["window"]
        self.assertEqual(w["closes"] - w["opened"], 480*60)
        for item in plan["items"]:
            job = p.saved / item["id"] / "job"
            c = json.loads((job / "coding-consent.json").read_bytes())
            self.assertLessEqual(c["terms"]["expires"] - c["approved_at"], 600)
            self.assertLess(c["terms"]["expires"], item["expires"])
            self.assertEqual(item["expires"], json.loads((job / "packet.json").read_bytes())["deadline"])
            terms = dict(c["terms"], expires=item["expires"])
            digest = sha256(json.dumps(terms, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
            self.assertEqual(item["plan"], digest)

    def test_window_rejects_bad_or_late_starts(self):
        for value in ("1441", "1440 86400", "5 170", "60 3600", "10 -1", "12 0", "4 1 2"):
            out = self.p.drive(self.args.replace("\n10\n", "\n"+value+"\n"))
            self.assertNotIn("LIVE REVIEW", out, value)
            self.assertFalse(self.p.wire.exists(), value)

    def test_profile_change_does_not_get_new_consent(self):
        self.box.write_text(self.box.read_text().replace('exec "$HOME/first"',
            'echo \'%s\' > "%s"\nexec "$HOME/first"' % (
                json.dumps(dict(self.p.settings, stop_at_percent=65)), self.p.profile)))
        out = self.p.drive(self.args.replace("\n10\n", "\n60\n"))
        self.assertIn("Registered label.", out)
        self.assertNotIn("Registered other.", out)
        self.assertFalse((self.other / "coding-consent.json").exists())

    def test_read_historical_plan_without_window(self):
        self.p.drive(self.args)
        folder, = self.batch.iterdir()
        old = json.loads((folder / "plan.json").read_bytes())
        old.pop("window", None)
        raw = json.dumps(old).encode()
        legacy = self.batch / sha256(raw).hexdigest()
        legacy.mkdir(mode=0o700)
        (legacy / "plan.json").write_bytes(raw)
        rows = self.p.call("batch-status", self.p.store, legacy.name)
        self.assertEqual([r["status"] for r in rows], ["not_started"] * 2)

    def test_both_returns_and_no_forwarding(self):
        self.rules("pending")
        p = self.p
        out = p.drive(self.args)
        self.assertIn("Batch finished", out)
        self.assertIn("Batch label | passed", out)
        self.assertIn("Batch other | unchecked", out)
        self.assertEqual(len(p.call("briefing", p.store)), 2)
        self.assertNotIn("pending", json.loads(json.loads(p.wire.read_bytes().splitlines()[-1])
                         ["params"]["input"][0]["text"])["source"])
        self.assertEqual(p.call("history", p.store, "other"), [])
        folder, = self.batch.iterdir()
        plan = json.loads((folder / "plan.json").read_bytes())
        for i, item in enumerate(plan["items"]):
            consent = p.saved / item["id"] / "job/coding-consent.json"
            self.assertEqual(item["plan"], json.loads(consent.read_bytes())["reviewed"])
            self.assertTrue((folder / f"result-{i}.json").exists())
        self.assertIn("Need at least two", p.drive(self.args))
        status = p.call("batch-status", p.store, folder.name)
        self.assertEqual([r["status"] for r in status], ["passed", "unchecked"])
        (folder / "result-1.json").unlink()
        self.assertEqual(p.call("batch-status", p.store, folder.name)[1]["status"], "inspect")
        (folder / "plan.json").write_text("{}")
        p.call("batch-status", p.store, folder.name, code=2)

    def test_mismatch_stops(self):
        self.rules("absent")
        out = self.p.drive(self.args)
        self.assertIn("Batch label | failed", out)
        self.assertNotIn("Registered other.", out)
        self.assertFalse((self.other / "coding-consent.json").exists())

        folder, = self.batch.iterdir()
        status = self.p.call("batch-status", self.p.store, folder.name)
        self.assertEqual([r["status"] for r in status], ["failed", "not_started"])

    def test_mismatch_continue(self):
        self.rules("absent")
        out = self.p.drive(self.args.replace("stop", "continue"))
        self.assertIn("Batch label | failed", out)
        self.assertIn("Registered other.", out)

    def test_drift_overrides_continue(self):
        self.box.write_text(self.box.read_text().replace('exec "$HOME/first"',
            'echo stale > "' + str(self.p.base / "other.js") + '"\nexec "$HOME/first"'))
        out = self.p.drive(self.args.replace("stop", "continue"))
        self.assertIn("Stopped before other", out)
        self.assertFalse((self.other / "coding-consent.json").exists())

    def test_malformed_rules_no_send(self):
        (self.folder / "other.json").write_text("{}")
        self.assertIn("Invalid text checks", self.p.drive(self.args))
        self.assertFalse(self.p.wire.exists())

    def test_cancel_before_run(self):
        for value in ("allow label", "allow other", "start 2"):
            self.p.drive(self.args.replace(value, "no"))
            self.assertFalse(self.p.wire.exists())
            self.assertFalse(self.batch.exists())

    def test_distinct_targets(self):
        self.p.drive(self.p.create.replace("label\n", "duplicate\n") + "q\n")
        self.assertIn("Repeated target", self.p.drive("w\nlabel duplicate\nstop\n10\nq\n"))
        self.assertFalse(self.p.wire.exists())


if __name__ == "__main__":
    unittest.main()
