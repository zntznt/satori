"""Detached Git handoff against a disposable, synthetic CLI and repository."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/prepare-terminal"
TARGET = "src/terminal.blood"


class Prepare(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.repo = self.home / "repo"
        self.out = self.home / ".cache/run"
        self.out.mkdir(parents=True, mode=0o700)
        self.env = dict(HOME=str(self.home), PATH="/usr/bin:/bin")
        (self.repo / "scripts").mkdir(parents=True)
        (self.repo / "src").mkdir()
        self.target = self.repo / TARGET
        self.target.write_text("old")
        shutil.copy(SCRIPT, self.repo / "scripts")
        shutil.copy(SCRIPT.with_name("track-terminal"), self.repo / "scripts")
        shutil.copy(SCRIPT.with_name("merge-readiness"), self.repo / "scripts")
        (self.home / "store").mkdir(mode=0o700)
        cli = self.repo / "satori"
        cli.write_text("""#!/bin/sh
if [ "$2" = verification-stage ]; then
    mkdir -p "$7/after/src"
    printf new > "$7/after/src/terminal.blood"
    cp "$HOME/plan.json" "$7/plan.json"
else
    cat "$HOME/$2"
fi
""")
        cli.chmod(0o700)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "test: fixture")
        self.destination = self.git("branch", "--show-current").strip().decode()
        self.save("situation", dict(situation=dict(health="current", attention="needs_review", revision="a"*64),
                                    decision=dict(review=dict(proposal="b"*64))))
        self.save("history", [])
        item = dict(file=TARGET, before=hashlib.sha256(b"old").hexdigest(),
                    after=hashlib.sha256(b"new").hexdigest())
        pins = dict(review="a"*64, proposal="b"*64, before_tree="b", after_tree="a")
        plan = dict(pins, inputs=[item], target=TARGET)
        self.save("plan.json", plan)
        key = hashlib.sha256((self.home / "plan.json").read_bytes()).hexdigest()
        self.save("verification-plan", dict(digest=key, plan=plan))
        self.result = dict(pins, plan=key, target=TARGET, adapter="terminal-linux-v3",
                           after=dict.fromkeys(["build", "terminal", "manual", "hosted"], "passed"))
        self.save("verification-evidence", [self.result])

    def save(self, name, data):
        (self.home / name).write_text(json.dumps(data))

    def git(self, *args):
        return sp.check_output(["git", *args], cwd=self.repo, env=self.env)

    def check(self, *token, ok=False):
        result = sp.run(["scripts/prepare-terminal", "prepare" if token else "preview",
                         self.home / "store", "id", self.out, *token], cwd=self.repo, env=self.env,
                        capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_detached_only(self):
        token = json.loads(self.check(ok=True))["token"]
        self.check("wrong")
        self.assertFalse(list(self.out.iterdir()))
        self.check(token, ok=True)
        self.assertEqual((self.out / "tree" / TARGET).read_text(), "new")
        self.assertEqual(self.target.read_text(), "old")
        self.assertEqual(self.git("status", "--porcelain"), b"")
        self.assertEqual(self.git("-C", str(self.out / "tree"), "branch", "--show-current"), b"")
        self.check(token)

    def test_evidence_and_history(self):
        token = json.loads(self.check(ok=True))["token"]
        for data in ([], [dict(self.result, adapter="terminal-linux-v2")],
                     [dict(self.result, plan="other")],
                     [self.result, dict(self.result, after=dict(self.result["after"], hosted="failed"))]):
            self.save("verification-evidence", data)
            self.check()
        self.save("verification-evidence", [self.result])
        self.save("history", [dict(action=dict(kind="add_context"))])
        self.check(token)
        self.target.write_text("dirty")
        self.check()
        self.assertFalse(list(self.out.iterdir()))


    def prepared(self):
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.check(json.loads(self.check(ok=True))["token"], ok=True)
        self.tree = self.out / "tree"
        self.subject = "feat(terminal): explain review effects"
        self.base = self.git("rev-parse", "HEAD").strip().decode()
        self.preview = json.loads(self.integrate(ok=True))
        self.permit = self.preview["permit"]

    def integrate(self, permit=None, answer="", ok=False):
        cmd = ["scripts/prepare-terminal", "commit" if permit else "commit-preview",
               self.home / "store", "id", self.out, self.subject]
        if permit:
            cmd.append(permit)
        result = sp.run(cmd, cwd=self.repo, env=self.env, text=True, input=answer,
                        capture_output=True, timeout=12)
        self.assertEqual(result.returncode == 0, ok, (result.stdout, result.stderr))
        return result.stdout

    def observation(self):
        return json.loads((self.home / "store.integration" / ("a"*64 + ".json")).read_text())

    def refresh(self, code=0):
        result = sp.run(["scripts/track-terminal", self.home / "store", "id", self.out,
                         self.destination], cwd=self.repo, env=self.env, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr)
        return self.observation()["state"]

    def assess(self, code=0):
        result = sp.run(["scripts/merge-readiness", self.home / "store", "id", self.out,
                         self.destination], cwd=self.repo, env=self.env,
                        capture_output=True, timeout=12)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def committed(self):
        self.prepared()
        self.integrate(self.permit, "commit id\n", ok=True)

    def test_merge_assessment(self):
        self.committed()
        first = self.assess()
        self.assertEqual(first["result"], "ready")
        self.assertFalse(first["authorized"])
        self.assertEqual(first["tip"], self.base)
        self.assertEqual(self.git("show", first["tree"] + ":" + TARGET), b"new")
        companion = self.repo / "companion"
        companion.write_text("changed")
        self.assertEqual(self.assess(3)["result"], "checkout_changed")
        self.git("add", "companion")
        self.git("commit", "-qm", "test: advance destination")
        head = self.git("rev-parse", "HEAD").strip().decode()
        plan = json.loads((self.home / "verification-plan").read_text())
        plan["digest"] = "e"*64
        companion_sha = hashlib.sha256(companion.read_bytes()).hexdigest()
        plan["plan"]["inputs"].append(dict(file="companion", before=companion_sha, after=companion_sha))
        self.save("verification-plan", plan)
        self.assertEqual(self.assess(3)["result"], "reverify")
        record = dict(self.result, plan=plan["digest"])
        failed = dict(record, after=dict(record["after"], hosted="failed"))
        self.save("verification-evidence", [self.result, record, failed])
        self.assertEqual(self.assess(3)["result"], "failed_checks")
        self.save("verification-evidence", [self.result, record])
        ready = self.assess()
        self.assertEqual(ready["result"], "ready")
        self.assertEqual(ready["tip"], head)
        self.assertNotEqual(ready["tree"], first["tree"])
        self.assertEqual(self.git("show", ready["tree"] + ":companion"), b"changed")
        self.assertEqual(self.git("rev-parse", "HEAD").strip().decode(), head)
        self.assertEqual(self.target.read_text(), "old")
        self.assertFalse(self.git("status", "--porcelain"))
        plan["plan"]["inputs"][-1]["after"] = "0"*64
        self.save("verification-plan", plan)
        self.assertEqual(self.assess(3)["result"], "checkout_changed")

    def test_conflict_blocks_readiness(self):
        self.committed()
        self.target.write_text("unrelated edit")
        self.git("commit", "-qam", "test: conflicting target")
        self.assertEqual(self.assess(3)["result"], "conflict")
        self.assertEqual(self.target.read_text(), "unrelated edit")
        self.assertFalse(self.git("status", "--porcelain"))

    def test_merge_assessment_does_not_reopen_merged_work(self):
        self.committed()
        self.git("merge", "--ff-only", self.preview["branch"])
        self.assertEqual(self.assess(3)["state"], "merged")

    def test_track_local_and_merged(self):
        self.prepared()
        self.assertEqual(self.observation()["state"], "prepared")
        self.integrate(self.permit, "commit id\n", ok=True)
        status = self.observation()
        self.assertEqual(status["state"], "committed")
        self.assertEqual(status["destination"], self.destination)
        self.assertEqual(status["branch"], self.preview["branch"])
        self.git("merge", "--ff-only", status["branch"])
        self.assertEqual(self.refresh(), "merged")
        self.assertEqual(self.git("status", "--porcelain"), b"")

    def test_sample_committed_destination_not_assignment_or_worktree(self):
        self.committed()
        self.git("merge", "--ff-only", self.preview["branch"])
        self.target.write_text("dirty")
        self.assertEqual(self.refresh(), "merged")
        self.assertEqual(self.observation()["target_state"], "exact")
        for data, expected in [("later", "changed"), ("old", "original"), (None, "unavailable")]:
            if data is None:
                self.target.unlink()
            else:
                self.target.write_text(data)
            self.git("commit", "-qam", "test: change destination")
            self.assertEqual(self.refresh(), "merged")
            self.assertEqual(self.observation()["tip"], self.git("rev-parse", "HEAD").strip().decode())
            self.assertEqual(self.observation()["target_state"], expected)

    def test_track_drift(self):
        self.prepared()
        changed = self.tree / TARGET
        changed.write_text("other")
        self.assertEqual(self.refresh(3), "blocked")
        self.assertEqual(self.observation()["reason"], "worktree_drift")
        changed.write_text("new")
        self.integrate(self.permit, "commit id\n", ok=True)
        receipt = self.out / "committed.json"
        saved = receipt.read_bytes()
        receipt.write_text("{}")
        self.assertEqual(self.refresh(3), "blocked")
        receipt.write_bytes(saved)
        self.git("branch", "-f", self.preview["branch"], self.base)
        self.assertEqual(self.refresh(3), "blocked")
        self.assertEqual(self.observation()["reason"], "branch_mismatch")
        self.assertEqual(self.target.read_text(), "old")

    def test_commit_requires_exact_approval(self):
        self.prepared()
        self.assertIn("+new", self.preview["diff"])
        self.assertNotEqual(self.permit, (self.out / "prepared").read_text().strip())
        self.integrate("bad", "commit id\n")
        for answer in ("", "yes\n", "commit other\n", "commit id"):
            self.integrate(self.permit, answer)
        self.subject = "fix: change subject"
        self.integrate(self.permit, "commit id\n")
        self.subject = "feat: inject\nsecond line"
        self.integrate()
        self.assertFalse((self.out / "decision.json").exists())
        self.assertEqual(self.git("-C", str(self.tree), "rev-parse", "HEAD").strip().decode(), self.base)

    def test_local_commit_and_replay(self):
        self.prepared()
        self.integrate(self.permit, "commit id\n", ok=True)
        decision = json.loads((self.out / "decision.json").read_text())
        result = json.loads((self.out / "committed.json").read_text())
        self.assertEqual(decision, {k: v for k, v in self.preview.items()
                                   if k not in ("effect", "diff")})
        self.assertEqual(result["permit"], self.permit)
        branch = result["branch"]
        self.assertEqual(self.git("rev-parse", branch).strip().decode(), result["commit"])
        self.assertEqual(self.git("show", branch + ":" + TARGET), b"new")
        self.assertEqual(self.git("rev-parse", branch + "^"), self.git("rev-parse", "HEAD"))
        self.assertEqual(self.git("status", "--porcelain"), b"")
        self.assertEqual(self.target.read_text(), "old")
        self.integrate(self.permit, "commit id\n")

    def test_worktree_drift_and_branch_collision(self):
        self.prepared()
        changed = self.tree / TARGET
        changed.write_text("other")
        self.integrate(self.permit, "commit id\n")
        changed.write_text("new")
        extra = self.tree / "extra"
        extra.write_text("unrelated")
        self.integrate(self.permit, "commit id\n")
        extra.unlink()
        self.git("-C", str(self.tree), "add", TARGET)
        self.integrate(self.permit, "commit id\n")
        self.git("-C", str(self.tree), "restore", "--staged", TARGET)
        self.git("branch", self.preview["branch"])
        self.integrate(self.permit, "commit id\n")
        self.assertFalse((self.out / "decision.json").exists())

    def test_recheck_owner_and_evidence(self):
        self.prepared()
        self.save("situation", dict(situation=dict(health="current", attention="answered")))
        self.save("history", [dict(action=dict(kind="request_changes"))])
        self.integrate(self.permit, "commit id\n")
        self.save("history", [dict(action=dict(kind="keep_draft"))])
        self.integrate(self.permit, "commit id\n")
        self.save("history", [])
        self.save("situation", dict(situation=dict(health="current", attention="needs_review")))
        self.save("verification-evidence", [])
        self.integrate(self.permit, "commit id\n")
        self.assertFalse((self.out / "decision.json").exists())

    def test_hook_cannot_publish_changed_subject(self):
        self.prepared()
        hook = self.repo / ".git/hooks/commit-msg"
        hook.write_text('#!/bin/sh\necho "feat: not reviewed" > "$1"\n')
        hook.chmod(0o700)
        self.integrate(self.permit, "commit id\n")
        self.assertTrue((self.out / "decision.json").exists())
        self.assertFalse((self.out / "committed.json").exists())
        self.assertFalse(self.git("branch", "--list", self.preview["branch"]))
        self.assertEqual(self.git("rev-parse", "HEAD").strip().decode(), self.base)

    def test_hook_refusal_spends_decision(self):
        self.prepared()
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o700)
        self.integrate(self.permit, "commit id\n")
        self.assertTrue((self.out / "decision.json").exists())
        self.assertFalse((self.out / "committed.json").exists())
        self.assertEqual(self.observation()["reason"], "incomplete_receipts")
        hook.unlink()
        self.integrate(self.permit, "commit id\n")
        self.assertFalse(self.git("branch", "--list", self.preview["branch"]))

if __name__ == "__main__":
    unittest.main()
