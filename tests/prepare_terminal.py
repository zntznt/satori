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
        cli = self.repo / "satori"
        cli.write_text("""#!/bin/sh
if [ "$2" = verification-stage ]; then
    mkdir -p "$7/after/src"
    printf new > "$7/after/src/terminal.blood"
else
    cat "$HOME/$2"
fi
""")
        cli.chmod(0o700)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "test: fixture")
        self.save("situation", dict(situation=dict(health="current", attention="needs_review")))
        self.save("history", [])
        item = dict(file=TARGET, before=hashlib.sha256(b"old").hexdigest(),
                    after=hashlib.sha256(b"new").hexdigest())
        pins = dict(review="r", proposal="p", before_tree="b", after_tree="a")
        self.save("verification-plan", dict(digest="plan", plan=dict(pins, inputs=[item])))
        self.result = dict(pins, plan="plan", target=TARGET, adapter="terminal-linux-v3",
                           after=dict.fromkeys(["build", "terminal", "manual", "hosted"], "passed"))
        self.save("verification-evidence", [self.result])

    def save(self, name, data):
        (self.home / name).write_text(json.dumps(data))

    def git(self, *args):
        return sp.check_output(["git", *args], cwd=self.repo, env=self.env)

    def check(self, *token, ok=False):
        result = sp.run(["scripts/prepare-terminal", "prepare" if token else "preview",
                         "store", "id", self.out, *token], cwd=self.repo, env=self.env,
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


if __name__ == "__main__":
    unittest.main()
