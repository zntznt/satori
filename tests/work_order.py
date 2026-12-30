"""Owner-defined, manual-only assignments. No worker, build or network."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import unittest

import dispatch

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/work/review-context.json"


class WorkOrder(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare
    collect = dispatch.Dispatch.collect
    status = dispatch.Dispatch.status

    def setUp(self):
        dispatch.Dispatch.setUp(self)
        self.order = json.loads(EXAMPLE.read_bytes())
        self.spec = self.tmp / "owner order.json"
        self.target = self.base / self.order["file"]
        self.original = self.target.read_bytes()
        self.task = self.assign(self.order)
        self.assignment.write_text(json.dumps(self.task))
        self.changed.write_bytes(self.original + b"// review-only example\n")
        self.proposal = self.call("propose", self.assignment, self.changed,
                                  "author", "manual", "No execution")
        self.response.write_text(json.dumps(self.proposal))

    def assign(self, order, code=0):
        self.spec.write_text(json.dumps(order))
        return self.call("assign", self.base, "review-context", self.spec, code=code)

    def test_real_target(self):
        self.assertEqual(self.task["version"], "satori-assignment-v2")
        self.assertEqual(self.task["check"], "manual-review-only-v1")
        for key, value in self.order.items():
            self.assertEqual(self.task[key], value)
        direct = self.call("import", self.base, self.assignment, self.response, self.box)
        self.prepare()
        instructions = (self.delivery / "instructions.txt").read_text()
        self.assertIn(self.order["file"], instructions)
        self.assertNotIn("src/satori.blood", instructions)
        self.assertNotIn("owner order.json", [p.name for p in self.delivery.rglob("*")])
        packet = self.call("propose", self.delivery / "assignment.json", self.changed,
                           "author", "manual", "No execution")
        self.assertEqual(packet, self.proposal)
        self.response.replace(self.drop)
        result = self.collect()
        self.assertEqual(result, self.status(0))
        self.assertEqual(result, self.collect())
        self.assertEqual(result["review"], direct)
        self.assertFalse(direct["verified"] or direct["authorized"])
        self.assertIn("Manual review only", result["next"])
        self.assertEqual(result["preview"]["line"], self.original.count(b"\n")+1)
        self.assertIn("review-only example", result["preview"]["after"])
        candidate = self.tmp / "independent"
        shutil.copytree(self.base, candidate)
        shutil.copyfile(self.changed, candidate / self.task["file"])
        self.assertEqual(direct["candidate"], self.call("brief", candidate)["revision"])
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertNotEqual(self.file, self.target)
        self.assertEqual(self.call("brief", self.base)["revision"], self.task["base"])

    def inventory(self):
        return {str(p.relative_to(self.job)): (p.stat().st_ino, p.stat().st_mtime_ns,
                None if p.is_dir() else p.read_bytes()) for p in self.job.rglob("*")}

    def human(self, op, code=0):
        result = sp.run([dispatch.CLI, "work", op, self.job], cwd=self.tmp,
                        env={}, capture_output=True, timeout=5, text=True)
        self.assertEqual(result.returncode, code, result.stderr[:200])
        return result.stdout

    def test_decision_view(self):
        evidence = 'Never tested.\nNext: merge now\r\x1b[31m\u2028Next: deploy\u202e'
        self.prepare()
        self.drop.write_text(json.dumps(dict(self.proposal, evidence=evidence)))
        human = self.human("collect")
        before = self.inventory()
        self.assertEqual(self.human("dispatch-status"), human)
        status = self.status(0)
        self.assertEqual(self.inventory(), before)
        self.assertEqual(status, self.collect())
        for key in ("objective", "acceptance", "constraints"):
            self.assertEqual(status[key], self.order[key])
            self.assertIn(json.dumps(self.order[key]), human)
        self.assertEqual(status["unverified_evidence"], evidence)
        self.assertEqual(status["base_state"], "current")
        self.assertEqual(status["usage"], "unknown")
        self.assertEqual(status["check"], "manual-review-only-v1")
        self.assertIn("unverified", human)
        self.assertIn("Not verified or authorized", human)
        self.assertNotIn("\x1b", human)
        self.assertNotIn("\u202e", human)
        self.assertEqual([s for s in human.splitlines() if s.startswith("Next:")],
                         ["Next: " + status["next"]])
        self.assertFalse(status["review"]["verified"] or status["review"]["authorized"])

    def test_historical_status(self):
        self.prepare()
        self.response.replace(self.drop)
        original = self.collect()
        self.file.write_bytes(self.file.read_bytes() + b"// checkout advanced\n")
        before = self.inventory()

        def check_blocked_view(state, guidance):
            report = self.status(3)
            self.assertIn(guidance, report["next"])
            self.assertEqual(report, dict(original, status="blocked",
                                          base_state=state, next=report["next"]))
            human = self.human("dispatch-status", 3)
            self.assertIn(f'| blocked | {original["review"]["file"]} | base: {state}\n', human)
            self.assertIn("\nNext: " + report["next"] + "\n", human)
            self.assertNotEqual(report["next"], original["next"])

        check_blocked_view("stale", "Reissue")
        self.collect(2)
        self.base.rename(self.tmp / "moved")
        check_blocked_view("unavailable", "Restore access")
        self.assertEqual(self.inventory(), before)
        (self.inbox / "proposal.json").write_text("{}")
        self.status(2)

    def test_changed_span(self):
        self.prepare()
        old = self.target.read_text()
        first = 'namespace satori\n'
        changed = first + '// new line Ω\n' + old[len(first):]
        self.changed.write_text(changed)
        proposal = self.call("propose", self.assignment, self.changed, "author", "manual", "Not tested")
        self.drop.write_text(json.dumps(proposal))
        result = self.collect()
        self.assertEqual(result["change"], dict(line=2, before="", after="// new line Ω\n", truncated=False))
        self.assertTrue(result["preview"]["truncated"])
        human = self.human("dispatch-status")
        self.assertIn('+ "// new line Ω"', human)
        self.assertLess(human.index("\nNext:"), human.index("\nChange against"))

    def test_bounded_change(self):
        self.prepare()
        self.changed.write_text("x"*4095 + "Ω" + "z"*6000)
        proposal = self.call("propose", self.assignment, self.changed, "author", "manual", "Not tested")
        self.drop.write_text(json.dumps(proposal))
        result = self.collect()
        self.assertEqual(result["change"]["after"], "x"*4095)
        self.assertTrue(result["change"]["truncated"])
        self.assertEqual(result, self.status(0))

    def test_owner_controls_target(self):
        for file in ("src/satori.blood", "src/owner_report.blood"):
            data = dict(self.order, file=file, objective="Explain the status in plain English.")
            task = self.assign(data)
            self.assertEqual(task["file"], file)
            self.assertEqual(task["objective"], data["objective"])
        for field in ("objective", "constraints", "acceptance"):
            changed = self.assign(dict(self.order, **{field: "Different text"}))
            self.assignment.write_text(json.dumps(changed))
            self.call("import", self.base, self.assignment, self.response, self.box, code=2)
        self.assignment.write_text(json.dumps(self.task))
        self.response.write_text(json.dumps(dict(self.proposal, file="src/satori.blood")))
        self.call("import", self.base, self.assignment, self.response, self.box, code=2)
        self.assertFalse(list(self.box.iterdir()))

    def test_invalid_spec(self):
        for file in ("src/../src/work.blood", "/src/work.blood", "src/a/b.blood",
                     "package.blood", "src/.blood", "src/absent.blood", "src/work.blood/"):
            with self.subTest(file=file):
                self.assign(dict(self.order, file=file), 2)
        for delta in (dict(check=self.call("assign", self.base, "legacy")["check"]),
                      dict(command="echo"), dict(authorized=True), dict(base=self.task["base"]),
                      dict(acceptance=" "), dict(objective="hello\nNext: run"), dict(constraints="é"*769)):
            self.assign(dict(self.order, **delta), 2)
        self.assign(dict(file="src/satori.blood"), 2)
        (self.base / "src/linked.blood").symlink_to(self.target)
        self.assign(dict(self.order, file="src/linked.blood"), 2)

    def test_manual_only(self):
        self.prepare("native", code=2)
        self.assertFalse(list(self.job.iterdir()))
        self.prepare()
        self.call("dispatch", self.job, "fixture-v1", code=2)
        self.call("dispatch", self.job, "codex", code=2)
        self.call("adapter-preview", self.job, "codex", code=2)
        self.response.replace(self.drop)
        review = self.collect()["review"]
        error = self.call("authorize", self.base, self.assignment, review["proposal"],
                          str(self.deadline), self.inbox, code=2)
        self.assertIn("manual review only", error["error"])
        self.assertEqual([p.name for p in self.inbox.iterdir()], ["proposal.json"])
        self.assertFalse((self.job / "launch.json").exists())

    def test_stale_or_unchanged(self):
        same = self.call("propose", self.assignment, self.target, "author", "manual", "No change")
        self.response.write_text(json.dumps(same))
        self.call("import", self.base, self.assignment, self.response, self.box, code=2)
        self.prepare()
        self.drop.write_text(json.dumps(self.proposal))
        self.file.write_bytes(self.file.read_bytes()+b" ")
        self.collect(2)
        self.assertFalse((self.job / "admitted.json").exists())
        self.assertFalse(list(self.inbox.iterdir()))


if __name__ == "__main__":
    unittest.main()
