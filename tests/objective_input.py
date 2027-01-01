"""Run-scoped knowledge transfer via the offline Codex peer."""
import json
from pathlib import Path
import unittest
import subprocess

import objective


class Followup(unittest.TestCase):
    keep_first = "1\n1\nPrivate first reason\nyes\nb\n"
    keep_second = "2\n1\nPrivate second reason\nyes\nb\n"
    create = "i\nsynthesis\nCompare both drafts\nState disagreements\nCite reference numbers\n60\nyes\n"
    submit = "j\nsynthesis\nd\nsend synthesis\nq\n"

    def setUp(self):
        f = self.f = objective.Objective()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.p = f.p
        self.job = self.p.saved / "synthesis/job"

    def setup_run(self, roles="other label"):
        self.f.launch = self.f.launch.replace("label other", roles)
        self.folder = self.f.run_case()
        self.p.fake_peer("ok", "synthesis", "Two proposals compared.", "SATORI_OUTPUT")

    def bundle(self):
        root = Path(json.loads((self.job / "packet.json").read_text())["root"])
        return json.loads((root / "input.json").read_text())

    def save(self):
        self.setup_run()
        out = self.f.open(self.keep_first + self.keep_second + self.create + "\nq\n")
        self.assertIn("Saved synthesis.", out, out[-1800:])
        self.assertFalse((self.job / "coding-consent.json").exists())

    def task(self):
        raw = json.loads(self.p.wire.read_bytes().splitlines()[-1])["params"]["input"][0]["text"]
        for private in ["Private first", "Private second", "Local decision only", "Both retain exports",
                        "Private lead", self.folder.name, str(self.p.tmp)]:
            self.assertNotIn(private, raw)
        return json.loads(raw)

    def test_declared_order_and_explicit_new_grant(self):
        self.setup_run()
        out = self.f.open(self.keep_first + self.keep_second + "l\nPrivate lead\nyes\n" +
                          self.create + "j\nd\nsend synthesis\nq\n")
        self.assertIn("Select synthesis in All", out, out[-1800:])
        self.assertIn("I ready: prepare a local follow-up from 2 kept draft(s). Nothing sent.", out)
        first = out.index("Reference 1 -> review 2 -> other")
        second = out.index("Reference 2 -> review 1 -> label")
        self.assertLess(first, second)
        self.assertLess(second, out.index("New assignment ID (blank cancels)"))
        bundle = self.bundle()
        self.assertEqual(bundle["run"], self.folder.name)
        self.assertEqual([r["parent"] for r in bundle["inputs"]], ["other", "label"])
        self.assertEqual(self.task()["references"], [
            {k: r[k] for k in ["text", "digest"]} for r in bundle["inputs"]])
        self.assertIn("Input: kept other", out)

    def test_omit_optional_even_if_kept(self):
        self.setup_run("label")
        out = self.f.open(self.keep_first + self.keep_second + self.create + "\nq\n")
        self.assertIn("Saved synthesis.", out, out[-1500:])
        self.assertEqual([r["parent"] for r in self.bundle()["inputs"]], ["label"])
        self.assertIn("Excluded optional: other (even if kept)", out)
        self.assertNotIn("Reference 2 ->", out)
        route = self.p.saved / ".routing.json"
        route.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=68,
            routes=[dict(provider="codex", model=self.p.model, capabilities=["reference"], jobs=[])])))
        probe = self.p.tmp / "scripts/codex-capacity"
        probe.write_text("#!/bin/sh\necho '" + json.dumps(dict.fromkeys(
            ["fleet", "quota", "memory", "job_storage", "pressure"], "pass")) + "'\n")
        result = subprocess.run([self.p.release, "work", "route", self.p.store, "synthesis", "--json"],
                                env=self.p.env, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["capability"], "reference")
        self.assertIn("Source run: " + self.folder.name, self.p.drive(self.submit))
        self.assertIn("context", self.task())
        self.assertNotIn("references", self.task())

    def test_first_blocker_on_return_and_all_before_input(self):
        self.setup_run()
        wire = self.p.wire.read_bytes()
        out = self.f.open("i\nq\n")
        self.assertIn("I blocked. Review 2: no eligible current kept draft for other.", out)
        self.assertIn("Blocked: Review 2: no eligible current kept draft for other.", out)
        self.assertIn("Blocked: Review 1: no eligible current kept draft for label.", out)
        self.assertNotIn("New assignment ID", out)
        self.assertEqual(self.p.wire.read_bytes(), wire)
        self.assertFalse(self.job.exists())

    def test_single_oversized_keep_explains_limit(self):
        p = self.p
        source = "export const large = 'draft';\n"
        (p.base / "large.js").write_text(source + "x" * (16383 - len(source)))
        self.assertIn("Saved large", p.drive(p.create.replace("label", "large") + "q\n"))
        self.f.s.write(dict(id="large", gate="text", after=[]))
        folder = self.f.f.folder
        (folder / "large.json").write_bytes((folder / "label.json").read_bytes())
        p.fake_peer("ok", "large", "pending")
        self.f.launch = "m\nstudy\no\n1\nDecision?\nExport\nlarge\nstop\n10\n" + "\n" * 7 + "allow large\nstart 1\nq\n"
        self.f.run_case()
        out = self.f.open(self.keep_first + "i\nq\n")
        self.assertIn("kept draft is 16385 bytes; maximum 16384", out, out[-1300:])
        self.assertNotIn("New assignment ID", out)

    def test_no_implicit_keep_or_partial_bundle(self):
        self.setup_run()
        out = self.f.open("i\n" + self.keep_second + "i\nq\n")
        self.assertIn("current kept draft for other", out)
        self.assertIn("current kept draft for label", out)
        self.assertFalse(self.job.exists())
        self.assertEqual(self.p.call("history", self.p.store, "label"), [])

    def test_stale_measurement_before_dispatch(self):
        self.save()
        self.f.f.rules("changed")
        self.assertIn("Kept input changed", self.p.drive(self.submit))
        self.assertFalse((self.job / "coding-consent.json").exists())

    def test_missing_origin_proof_after_save(self):
        self.save()
        (self.folder / "proof-0.json").unlink()
        self.assertIn("Kept input changed", self.p.drive(self.submit))
        self.assertFalse((self.job / "coding-consent.json").exists())

    def test_missing_origin_after_return_preserves_history(self):
        self.save()
        self.assertIn("Select synthesis in All", self.p.drive(self.submit))
        (self.folder / "proof-0.json").unlink()
        out = self.p.drive("n\n1\nq\n")
        self.assertIn("Input: kept other", out)
        self.assertIn("Source run: " + self.folder.name, out)


if __name__ == "__main__":
    unittest.main()
