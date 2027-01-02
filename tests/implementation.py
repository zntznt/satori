"""A kept recommendation, real Git target, fake peer, no execution grant."""
import json
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess as sp
import unittest

import conditional_transfer
from assignment import ROOT


class Implementation(unittest.TestCase):
    def setUp(self):
        t = self.t = conditional_transfer.ConditionalTransfer()
        self.addCleanup(t.doCleanups)
        t.setUp()
        t.delivered("excluded-other-draft")
        p = self.p = t.p
        p.wire.rename(p.tmp / "recommendation-wire")
        p.fake_peer("ok", "patch", "new wording", "old wording")
        root = self.root = p.tmp / "checkout"
        root.mkdir()
        shutil.copytree(p.tmp / "scripts", root / "scripts")
        for script in ("prepare-terminal", "auto-verify", "track-terminal"):
            shutil.copy(ROOT / "scripts" / script, root / "scripts")
        mock = root / "scripts/verify-terminal"
        mock.write_text('#!/bin/sh\ntest "$1" = profile || exit 2\ntest ! -e "$HOME/missing" || exit 2\necho ' + "b"*64 + '\n')
        mock.chmod(0o700)
        (p.tmp / ".cache").mkdir(exist_ok=True)
        self.recipe = root / "examples/verification/terminal.json"
        self.recipe.parent.mkdir(parents=True)
        shutil.copy(ROOT / "examples/verification/terminal.json", self.recipe)
        for name in json.loads(self.recipe.read_bytes())["files"]:
            if name.startswith("scripts/"):
                continue
            dest = root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy(ROOT / name, dest)
        (root / "src").mkdir()
        self.target = root / "src/terminal.blood"
        self.target.write_text('namespace satori\n// old wording\n')
        p.release = shutil.copy(p.release, root / "satori")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "test: pin target")
        self.job = p.saved / "patch"
        self.open = "m\nstudy\nh\n1\n"
        self.keep = "2\n1\nprivate-owner-reason\nyes\nb\n"
        self.create = "m\n2\npatch\nChange wording only\n60\nyes\n\nq\n"
        self.submit = "j\npatch\nd\nsend patch\nq\n"

    def git(self, *args):
        return sp.check_output(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                "-c", "core.hooksPath=/dev/null", *args], cwd=self.root).decode().strip()

    def save(self):
        out = self.p.drive(self.open + self.keep + self.create)
        self.assertIn("Saved patch. Nothing sent.", out, out[-1900:])
        self.assertFalse(self.p.wire.exists())
        self.assertFalse((self.job / "job/coding-consent.json").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")

    def verify(self, expected):
        out = sp.run([self.p.release, "work", "verification-plan", self.p.store, "patch", self.recipe, "--json"],
                     env=self.p.env, capture_output=True, timeout=15)
        self.assertEqual(out.returncode == 0, expected, out.stdout[:500])

    def test_kept_to_real_source_and_reopen(self):
        self.save()
        out = self.p.drive(self.submit)
        self.assertIn("Registered patch.", out, out[-1500:])
        task = json.loads(json.loads(self.p.wire.read_bytes().splitlines()[-1])["params"]["input"][0]["text"])
        self.assertEqual(task["source"], self.target.read_text())
        self.assertEqual(task["context"]["text"], "export const example")
        self.assertEqual(task["assignment"]["file"], "src/terminal.blood")
        self.assertEqual(task["assignment"]["version"], "satori-assignment-v3")
        origin = json.loads((self.job / "implementation.json").read_bytes())
        for private in ["private-owner-reason", "excluded-other-draft", origin["head"], origin["run"], str(self.root)]:
            self.assertNotIn(private, json.dumps(task))
        self.assertEqual(self.git("status", "--porcelain"), "")
        out = self.p.drive(self.open + "d1\nv\nb\nq\n")
        for text in ["[D1] Review implementation patch", "new wording", "export const example", "[T] Preview"]:
            self.assertIn(text, out, out[-1500:])
        self.assertNotIn("[P] Preview detached", out)
        self.verify(True)
        (self.root / "unrelated").touch()
        self.verify(False)
        (self.root / "unrelated").unlink()
        (self.t.f.folder / "summary.json").write_text("{}")
        self.verify(False)
        out = self.p.drive(self.open + "d1\nv\nq\n")
        self.assertIn("new wording", out)
        self.assertNotIn("[T] Preview", out)

    def test_profile_refusal_before_consent(self):
        self.save()
        (self.p.tmp / "missing").touch()
        self.assertIn("verification profile unavailable", self.p.drive(self.submit))
        self.assertFalse(self.p.wire.exists())
        self.assertFalse((self.job / "job/coding-consent.json").exists())

    def test_detached_git_and_restart_with_fixture_results(self):
        self.prepare_change()

    def prepare_change(self):
        # Exercise real staging + Git, not execution. Explicit synthetic
        # adapter results in this throwaway workspace only.
        self.save()
        self.assertIn("Registered patch.", self.p.drive(self.submit))
        def call(*args):
            return json.loads(sp.check_output([self.p.release, "work", *args, "--json"], env=self.p.env))
        args = (self.p.store, "patch", self.recipe)
        pin = call("verification-plan", *args)["digest"]
        stage = self.p.tmp / "synthetic"
        stage.mkdir(mode=0o700)
        call("verification-stage", *args, pin, stage)
        grant, tools = "a"*64, "b"*64
        (stage / "claim").write_text(f"{grant}\n{tools}\n{pin}\n")
        for side in ("before", "after"):
            (stage / (side + ".log")).write_bytes(b"fixture")
            result = dict(build="passed", terminal="passed", manual="passed", hosted="passed",
                          log_sha256=sha256(b"fixture").hexdigest())
            (stage / (side + ".result")).write_text(json.dumps(result))
        call("verification-record", *args, pin, stage, grant, tools)
        original = self.target.read_bytes()
        head = self.git("rev-parse", "HEAD")
        index = (self.root / ".git/index").read_bytes()
        out = self.p.drive(self.open + "d1\n1\nCandidate only\nyes\np\nprepare patch\nq\n")
        self.assertIn("Inspect the diff there", out, out[-1800:])
        record = json.loads((self.job / "preparation.json").read_bytes())
        tree = Path(record["destination"]) / "tree"
        self.assertIn("new wording", (tree / "src/terminal.blood").read_text())
        self.assertEqual(self.git("-C", str(tree), "diff", "--name-only"), "src/terminal.blood")
        self.assertEqual(self.target.read_bytes(), original)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual((self.root / ".git/index").read_bytes(), index)
        again = self.p.drive(self.open + "d1\nq\n")
        self.assertIn(record["destination"], again)
        self.assertNotIn("[P] Preview detached", again)
        self.assertIn("Do not replay", again)

        return Path(record["destination"])

    def test_return_after_local_delivery(self):
        dest = self.prepare_change()
        self.assertIn("Saved sibling.", self.p.drive(self.open + self.create.replace("patch", "sibling")))
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "test@example.invalid")
        def script(*args, answer=""):
            return sp.check_output(args, cwd=self.root, env=self.p.env, input=answer,
                                   text=True, timeout=15)
        args = (self.p.store, "patch", dest, "fix: update wording")
        preview = json.loads(script("scripts/prepare-terminal", "commit-preview", *args))
        script("scripts/prepare-terminal", "commit", *args, preview["permit"], answer="commit patch\n")
        self.git("merge", "--ff-only", preview["branch"])
        track = ("scripts/track-terminal", self.p.store, "patch", dest, self.git("branch", "--show-current"))
        script(*track)
        wire = self.p.wire.read_bytes()
        out = self.p.drive("m\n@\n1\nd1\nq\n")
        for label in ("Delivered locally: D1", "[D1] View delivered change patch",
                      "Optional for delivered changes", "not live Git", self.git("rev-parse", "HEAD")[:12]):
            self.assertIn(label, out, out[-2300:])
        self.assertNotIn("Required reviews awaiting you", out)
        self.assertEqual(wire, self.p.wire.read_bytes())
        self.assertIn("sibling | saved | same scope delivered by D1; separate attempt", out)
        self.assertNotIn("Implementation history unavailable", out)
        evidence = Path(f"{self.p.store}.verification")
        hidden = evidence.rename(evidence.with_suffix(".hidden"))
        self.assertNotIn("Delivered locally:", self.p.drive(self.open + "q\n"))
        hidden.rename(evidence)
        observation = next(Path(f"{self.p.store}.integration").glob("*.json"))
        sample = json.loads(observation.read_bytes())
        observation.write_text(json.dumps({k: v for k, v in sample.items() if k not in ("target_state", "tip")}))
        self.assertNotIn("Delivered locally:", self.p.drive(self.open + "q\n"))
        observation.write_text(json.dumps(sample))
        self.target.write_text("changed")
        self.assertNotIn("Delivered locally:", self.p.drive(self.open + "q\n"))
        self.git("commit", "-qam", "test: change target")
        script(*track)
        out = self.p.drive(self.open + "q\n")
        self.assertIn("Inspect evidence: D1", out)
        self.assertNotIn("Delivered locally:", out)

    def test_requires_explicit_keep_and_confirmation(self):
        self.assertIn("No eligible kept", self.p.drive(self.open + "m\n2\nq\n"))
        self.p.drive(self.open + self.keep + self.create.replace("yes", "no"))
        self.assertFalse(self.job.exists())
        self.assertFalse(self.p.wire.exists())

    def test_stale_checkout_and_origin_stop_dispatch(self):
        self.save()
        path = self.job / "implementation.json"
        old = path.read_bytes()
        path.write_bytes(old + b" ")
        self.assertIn("Dispatch blocked", self.p.drive(self.submit))
        path.write_bytes(old)
        self.git("commit", "--allow-empty", "-qm", "test: move HEAD without changing target")
        self.assertIn("Dispatch blocked", self.p.drive(self.submit))
        self.assertFalse(self.p.wire.exists())
        self.assertFalse((self.job / "job/coding-consent.json").exists())


if __name__ == "__main__":
    unittest.main()
