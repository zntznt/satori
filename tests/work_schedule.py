"""Run preapproved dependencies using the offline batch fixture only."""
import json
import unittest

import work_batch


class Schedule(unittest.TestCase):
    def setUp(self):
        f = self.fixture = work_batch.Batch()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.p = f.p
        folder = self.p.tmp / "owner workspace.schedules"
        folder.mkdir(mode=0o700)
        self.path = folder / "study.json"
        self.first = dict(id="label", gate="text", after=[])
        self.next = dict(id="other", gate="keep", after=["label"])
        self.write(self.first, self.next)
        self.args = f.args.replace("label other", "@study").replace("stop", "continue")

    def write(self, *jobs):
        self.path.write_text(json.dumps(dict(version="work-schedule-v1", jobs=jobs)))

    def states(self):
        view = self.p.call("schedule", self.p.store, "study")
        return [row["status"] for row in view["rows"]]

    def recover(self, twice=False):
        p = self.p
        p.fake_peer("interrupted")
        p.drive(p.submit + "q\n")
        child = p.call("continue", p.store, "label")["id"]
        self.assertEqual(self.states(), ["blocked", "blocked"])
        if twice:
            p.drive("j\nlabel-next\nd\nsend label-next\nq\n")
            child = p.call("continue", p.store, child)["id"]
        p.fake_peer("ok", child)
        out = p.drive(f"j\n{child}\nd\nsend {child}\nq\n")
        self.assertIn(f"Registered {child}.", out)
        return child

    def test_recovered_text_gate_uses_original_rules_and_launches(self):
        self.fixture.rules("pending")
        original = self.path.read_bytes()
        child = self.recover()
        p = self.p
        view = p.call("schedule", p.store, "study")
        self.assertEqual(view["rows"][0]["recovered_by"], child)
        self.assertEqual(self.states(), ["satisfied", "ready"])
        self.assertFalse((self.fixture.other / "coding-consent.json").exists())
        self.fixture.rules("absent")
        self.assertEqual(self.states(), ["blocked", "blocked"])
        self.fixture.rules("pending")
        p.fake_peer("ok", "other")
        out = p.drive("w\n@study\nstop\n10\nallow other\nstart 1\nq\n")
        self.assertIn("label | satisfied via label-next", out)
        self.assertIn("Registered other.", out)
        self.assertEqual(original, self.path.read_bytes())

    def test_keep_successor_decision_unlocks_link(self):
        self.write(dict(self.first, gate="keep"), self.next)
        self.recover()
        p = self.p
        self.assertEqual(self.states(), ["blocked", "blocked"])
        out = p.drive("1\n1\nLooks good\nyes\nq\n")
        self.assertIn("@study -> other | Keep draft: ready", out)
        self.assertIn("@study -> other | ready", out)
        self.assertEqual(self.states(), ["satisfied", "ready"])
        self.assertFalse((self.fixture.other / "coding-consent.json").exists())
        p.file.write_text("source changed")
        self.assertEqual(self.states(), ["blocked", "blocked"])

    def test_chain_rechecks_each_link(self):
        self.fixture.rules("pending")
        child = self.recover(twice=True)
        self.assertEqual(self.states(), ["satisfied", "ready"])
        for f in [self.p.job / "guard-end.json", self.p.saved / "label-next/continuation.json",
                  self.p.saved / child / "checkpoint.json"]:
            original = f.read_bytes()
            f.write_text("{}")
            self.assertEqual(self.states(), ["blocked", "blocked"])
            f.write_bytes(original)
        self.assertEqual(self.states(), ["satisfied", "ready"])

    def test_successor_explicitly_scheduled_is_not_counted_twice(self):
        self.fixture.rules("pending")
        child = self.recover()
        self.write(self.first, dict(self.first, id=child, gate="keep"), self.next)
        self.assertEqual(self.states(), ["blocked", "blocked", "blocked"])

    def test_opt_in_prepared_successor_and_dependent(self):
        p, f = self.p, self.fixture
        lines = f.prepared_successor()
        self.assertEqual(self.states(), ["blocked", "blocked"])
        rows = p.call("schedule", p.store, "study+")["rows"]
        self.assertEqual([r["status"] for r in rows], ["ready", "conditional"])
        self.assertEqual(rows[0]["recovered_by"], "label-next")
        p.drive(lines.replace("allow other", "cancel"))
        self.assertFalse(p.wire.exists())
        out = p.drive(lines)
        self.assertIn("Recovery: label-next for label", out)
        self.assertIn("Registered other.", out, out[-1800:])
        folder, = f.batch.iterdir()
        status = p.call("batch-status", p.store, folder.name)
        self.assertEqual([(r["id"], r["status"]) for r in status],
                         [("label-next", "passed"), ("other", "unchecked")])
        self.assertEqual(self.states(), ["satisfied", "blocked"])

    def test_recovery_keeps_human_gate(self):
        p, f = self.p, self.fixture
        lines = f.prepared_successor()
        self.write(dict(self.first, gate="keep"), self.next)
        rows = p.call("schedule", p.store, "study+")["rows"]
        self.assertEqual([r["status"] for r in rows], ["ready", "blocked"])
        out = p.drive(lines.replace("allow other\nstart 2", "start 1"))
        self.assertIn("Registered label-next.", out)
        self.assertFalse((f.other / "coding-consent.json").exists())
        self.assertEqual(self.states(), ["blocked", "blocked"])

    def test_successor_mismatch_cannot_release_dependent(self):
        f = self.fixture
        lines = f.prepared_successor()
        f.rules("absent")
        out = self.p.drive(lines.replace("stop", "continue"))
        self.assertIn("Batch label-next | failed", out)
        self.assertIn("Skipped other", out)
        self.assertFalse((f.other / "coding-consent.json").exists())

    def test_separate_rules_or_broken_chain_hold_successor(self):
        p, f = self.p, self.fixture
        f.prepared_successor()
        rules = f.folder / "label-next.json"
        rules.write_bytes((f.folder / "label.json").read_bytes())
        for i in range(2):
            rows = p.call("schedule", p.store, "study+")["rows"]
            self.assertEqual([r["status"] for r in rows], ["blocked", "blocked"])
            if not i:
                rules.unlink()
                (p.saved / "label-next/checkpoint.json").write_text("{}")
        self.assertFalse(p.wire.exists())

    def test_late_successor_not_covered(self):
        f = self.fixture
        lines = f.prepared_successor()
        f.interrupt_first()
        out = self.p.drive(lines.replace("stop", "adaptive"))
        self.assertIn("Skipped other", out, out[-1800:])
        self.assertFalse((f.other / "coding-consent.json").exists())
        new = self.p.saved / "label-next-next"
        self.assertTrue((new / "checkpoint.json").exists())
        self.assertFalse((new / "job/coding-consent.json").exists())

    def test_success_unlocks_child(self):
        self.fixture.rules("pending")
        self.assertEqual(self.states(), ["ready", "conditional"])
        self.assertFalse(self.p.wire.exists())
        out = self.p.drive(self.args)
        self.assertIn("Registered other.", out)
        self.assertEqual(self.states(), ["satisfied", "blocked"])
        self.assertEqual(self.p.call("history", self.p.store, "label"), [])

    def test_skip_dependent_and_do_independent_work(self):
        f = self.fixture
        p = self.p
        (p.base / "dependent.js").write_text("draft")
        self.assertIn("Saved dependent", p.drive(p.create.replace("label", "dependent") + "q\n"))
        self.write(self.first, dict(self.next, id="dependent"), dict(self.next, after=[]))
        f.rules("absent")
        out = p.drive(self.args.replace("allow other", "allow dependent\nallow other")
                      .replace("start 2", "start 3"))
        self.assertIn("Skipped dependent", out)
        self.assertIn("Registered other.", out)
        self.assertFalse((p.saved / "dependent/job/coding-consent.json").exists())
        folder, = f.batch.iterdir()
        results = p.call("batch-status", p.store, folder.name)
        self.assertEqual([r["status"] for r in results], ["failed", "blocked", "unchecked"])
        self.assertEqual(self.states(), ["blocked", "blocked", "blocked"])

    def test_adaptive_closed_parent_skips_dependency(self):
        f = self.fixture
        p = self.p
        (p.base / "dependent.js").write_text("draft")
        p.drive(p.create.replace("label", "dependent") + "q\n")
        self.write(self.first, dict(self.next, id="dependent"), dict(self.next, after=[]))
        f.rules("pending")
        f.interrupt_first("interrupted")
        out = p.drive(self.args.replace("continue", "adaptive").replace("allow other", "allow dependent\nallow other")
                      .replace("start 2", "start 3"))
        folder, = f.batch.iterdir()
        rows = p.call("batch-status", p.store, folder.name)
        self.assertEqual([r["status"] for r in rows], ["handoff_prepared", "blocked", "unchecked"], out[-1800:])
        self.assertFalse((p.saved / "dependent/job/coding-consent.json").exists())
        self.assertTrue((p.saved / "label-next/checkpoint.json").exists())
        self.assertTrue((p.store / "other.json").exists())

    def test_keep_requires_real_decision_across_sessions(self):
        self.write(dict(self.first, gate="keep"), self.next)
        self.assertEqual(self.states(), ["ready", "blocked"])
        p = self.p
        out = p.drive("w\n@study\nstop\n10\nallow label\nstart 1\nq\n")
        self.assertIn("Registered label.", out)
        self.assertEqual(self.states(), ["blocked", "blocked"])
        self.assertFalse((self.fixture.other / "coding-consent.json").exists())
        p.drive("1\n1\nLooks good\nyes\nq\n")
        self.assertEqual(self.states(), ["satisfied", "ready"])
        self.assertIn("Registered other.", p.drive("w\n@study\nstop\n10\nallow other\nstart 1\nq\n"))

    def test_decision_to_selected_job_only(self):
        p = self.p
        self.write(dict(self.first, gate="keep"), self.next)
        p.drive("w\n@study\nstop\n10\nallow label\nstart 1\nq\n")
        (p.base / "extra.js").write_text("extra")
        self.assertIn("Saved extra", p.drive(p.create.replace("label", "extra") + "q\n"))
        self.write(dict(self.first, gate="keep"), self.next, dict(self.next, id="extra", after=[]))
        out = p.drive("1\n1\nKeep the design\nyes\nw\n1\nstop\n10\nallow other\nstart 1\nq\n")
        self.assertIn("@study -> other | Keep draft: ready", out)
        self.assertIn("Request changes: blocked by label", out)
        self.assertIn("@study -> other | ready", out)
        self.assertIn("Registered other.", out)
        self.assertEqual(self.states(), ["satisfied", "blocked", "ready"])
        self.assertFalse((p.saved / "extra/job/coding-consent.json").exists())

    def test_other_gate_and_request_changes(self):
        self.write(dict(self.first, gate="keep"), self.next)
        self.p.drive("w\n@study\nstop\n10\nallow label\nstart 1\nq\n")
        self.write(dict(self.first, gate="keep"), dict(self.next, id="missing", after=[]),
                   dict(self.next, after=["label", "missing"]))
        out = self.p.drive("1\n2\nNeeds work\nyes\nq\n")
        self.assertIn("Keep draft: blocked (waiting for missing)", out)
        self.assertNotIn("[W] Preview ready dependent work", out)
        self.assertEqual(self.states(), ["blocked"] * 3)
        self.assertFalse((self.fixture.other / "coding-consent.json").exists())

    def test_changed_schedule_stops(self):
        f = self.fixture
        f.rules("pending")
        f.box.write_text(f.box.read_text().replace('exec "$HOME/first"',
            'echo >> "' + str(self.path) + '"\nexec "$HOME/first"'))
        out = self.p.drive(self.args)
        self.assertIn("Schedule or evidence changed", out)
        self.assertFalse((f.other / "coding-consent.json").exists())

    def test_missing_rules_and_invalid_graph(self):
        self.assertEqual(self.states(), ["blocked", "blocked"])
        for jobs in [(self.first, self.first), (self.next, self.first),
                     (dict(self.first, after=["label"]),),
                     (self.first, dict(self.next, after=["label", "label"])),
                     (dict(self.first, gate="execute"),)]:
            self.write(*jobs)
            self.p.call("schedule", self.p.store, "study", code=2)
        self.assertFalse(self.p.wire.exists())


if __name__ == "__main__":
    unittest.main()
