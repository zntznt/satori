"""Queue acceptance and crash handling. Real Blood CLI; disposable runner."""
from hashlib import sha256
import json
import shutil
import subprocess as sp
import unittest

import live_turn

ROOT = live_turn.CLI.parent


class Queue(unittest.TestCase):
    def setUp(self):
        peer = live_turn.Live()
        self.peer = peer
        self.addCleanup(peer.doCleanups)
        peer.setUp()
        peer.wizard()
        peer.fake_peer("ok", before="Showing", after="Displaying")
        recipe = ROOT / "examples/verification/terminal.json"
        for name in json.loads(recipe.read_bytes())["files"]:
            p = peer.base / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, p)
        create = peer.create.replace("label.js", "src/terminal.blood")
        pages = ((peer.base / "src/terminal.blood").stat().st_size - 1) // 2048
        result = peer.drive(create + "j\nlabel\nd\n" + "\n"*pages + "send label\nq\n")
        self.assertIn("Registered label.", result[-2000:])
        self.store = peer.store
        self.root = peer.tmp / "owner adapter"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "examples/verification").mkdir(parents=True)
        shutil.copy(recipe, self.root / "examples/verification")
        shutil.copy(ROOT / "satori", self.root)
        shutil.copy(ROOT / "scripts/auto-verify", self.root / "scripts")
        (peer.tmp / ".cache").mkdir(exist_ok=True)
        heavy = peer.tmp / ".local/bin/heavy"
        heavy.write_text('#!/bin/bash\nexec "$@"\n')
        heavy.chmod(0o700)
        mock = self.root / "scripts/verify-terminal"
        mock.write_text("""#!/bin/bash
set -eu
if [[ $1 == resolve ]]; then
  recipe=examples/verification/terminal.json
  if [[ -f $2.jobs/$3/verification.json ]]; then recipe="$2.jobs/$3/verification.json"; fi
  ./satori work verification-plan "$2" "$3" "$recipe" --json |
      jq '{plan:.digest,grant_digest:("a"*64)}'
else
  echo "$1" >> launches
  exit 75
fi
""")
        mock.chmod(0o700)

    def command(self, mode, arg, answer="", code=0):
        r = sp.run([self.root / "scripts/auto-verify", mode, self.store, arg],
                   cwd=self.root, env=self.peer.env, text=True, input=answer,
                   capture_output=True, timeout=15)
        self.assertEqual(r.returncode, code, (r.stdout[-500:], r.stderr[-500:]))
        return r.stdout

    def queue(self):
        return self.command("queue", "label", "verify label\n").split(" | plan ")[1].split()[0]

    def status(self):
        group, = self.peer.call("briefing", self.store)
        review, = group["reviews"]
        self.assertNotIn(str(self.peer.tmp), json.dumps(review))
        return review["verification"]

    def custom_recipe(self):
        path = self.peer.saved / "label/verification.json"
        recipe = json.loads((ROOT / "examples/verification/engineering.json").read_bytes())
        recipe["checks"] = recipe["checks"][:4] + recipe["checks"][-1:]
        path.write_text(json.dumps(recipe))
        return path

    def test_recipe_change_after_queue_holds(self):
        recipe = self.custom_recipe()
        self.queue()
        recipe.write_text(recipe.read_text() + " ")
        self.command("watch", "0", code=2)
        self.assertFalse((self.root / "launches").exists())

    def test_extra_suite_required_and_failure_visible(self):
        recipe = self.custom_recipe()
        pin = self.queue()
        run = self.peer.tmp / "comparison"
        run.mkdir(mode=0o700)
        args = (self.store, "label", recipe, pin, run)
        call = self.peer.call
        call("verification-stage", *args)
        tools, grant = "b"*64, "a"*64
        (run / "claim").write_text(f"{grant}\n{tools}\n{pin}\n")
        for side in ("before", "after"):
            (run / (side + ".log")).write_bytes(b"fixture")
            result = dict(build="passed", terminal="passed", manual="passed",
                          hosted="passed", log_sha256=sha256(b"fixture").hexdigest())
            (run / (side + ".result")).write_text(json.dumps(result))
        record = ("verification-record", *args, grant, tools)
        call(*record, code=2)
        suites = run / "suites.json"
        pair = dict(capability="work-order-v1", before="passed", after="failed")
        for wrong in ([], [dict(pair, after="skipped")], [dict(pair, capability="dispatch-v1")]):
            suites.write_text(json.dumps(wrong))
            call(*record, code=2)
        suites.write_text(json.dumps([pair]))
        call(*record)
        self.assertEqual(self.status()[0]["status"], "candidate_failed")
        self.assertIn("work-order-v1: passed -> failed", self.peer.drive("1\ne\nq\n"))

    def test_runner_refuses_unknown_or_weaker_recipe(self):
        path = self.custom_recipe()
        recipe = json.loads(path.read_bytes())
        for checks in (recipe["checks"][:3], recipe["checks"] + [recipe["checks"][-1]],
                       recipe["checks"] + [dict(kind="test", capability="unknown")]):
            path.write_text(json.dumps(dict(recipe, checks=checks)))
            r = sp.run([ROOT / "scripts/verify-terminal", "profile", path,
                        sha256(path.read_bytes()).hexdigest()], capture_output=True)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn(b"unresolved", r.stderr)

    def test_workspace_verify_only_selected_draft(self):
        self.peer.release = self.root / "satori"
        wire = self.peer.wire.read_bytes()
        preview = self.peer.drive("1\nt\nyes\nq\n")
        label, = (line for line in preview.split("Choose action >")[0].splitlines()
                  if line.startswith("[T] "))
        self.assertIn("preview", label.lower())
        self.assertIn("confirm", label.lower())
        self.assertIn("Type verify label to queue and run now", preview)
        self.assertIn("not queued", preview)
        self.assertFalse((self.root / "launches").exists())
        # An earlier unrelated ticket must not take the foreground slot.
        folder = self.peer.tmp / "owner workspace.verify-queue"
        neighbor = "0"*64
        (folder / (neighbor + ".json")).write_text(json.dumps(dict(
            root=str(self.root), store=str(self.store), id="neighbor", plan=neighbor,
            expires="2999999999", history="a"*64, grant="b"*64, dir="unused")))
        (folder / (neighbor + ".json")).chmod(0o600)
        result = self.peer.drive("1\nt\nverify label\nq\n")
        self.assertIn("Claimed label", result)
        self.assertIn("unconfirmed: Worker command returned", result)
        self.assertFalse((folder / (neighbor + ".claimed")).exists())
        reopened = self.peer.drive("1\nq\n")
        self.assertIn("Reservation spent", reopened)
        self.assertNotIn("[T] Preview", reopened)
        self.assertEqual((self.root / "launches").read_text(), "queued\n")
        self.assertEqual(self.peer.wire.read_bytes(), wire)
        self.assertEqual(self.peer.call("history", self.store, "label"), [])

    def test_run_requires_displayed_review_and_history(self):
        plan = self.peer.call("verification-eligibility", self.store, "label",
                              self.root / "examples/verification/terminal.json")
        for review, history in ((plan["review"], "0"*64), ("0"*64, plan["history"])):
            r = sp.run([self.root / "scripts/auto-verify", "run", self.store, "label",
                        review, history], env=self.peer.env, text=True, input="verify label\n",
                       capture_output=True, timeout=15)
            self.assertEqual(r.returncode, 2)
            self.assertIn("review or history changed", r.stderr)
        self.assertFalse((self.root / "launches").exists())

    def test_queue_cancel(self):
        self.command("queue", "label", "yes\n", 2)
        self.assertIn("No queued", self.command("watch", "0"))
        pin = self.queue()
        self.assertIn("queued", self.command("status", pin))
        self.assertEqual(self.status()[0]["status"], "queued")
        self.assertEqual(self.status()[0]["plan"], pin)
        report = sp.check_output([ROOT / "satori", "work", "briefing", self.store], text=True)
        self.assertIn("queued: Waiting for pickup. Eligibility will be rechecked.\n", report)
        self.command("queue", "label", code=2)
        self.command("cancel", pin)
        self.assertEqual(self.status()[0]["status"], "cancel_requested")
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertFalse((self.root / "launches").exists())

    def test_claim_is_single_use(self):
        pin = self.queue()
        self.command("watch", "0", code=2)
        self.assertIn("claimed_check_evidence", self.command("status", pin))
        self.assertEqual(self.status()[0]["status"], "unconfirmed")
        self.assertIn("Worker command returned", self.command("status", pin))
        self.assertIn("Do not retry", self.command("status", pin))
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertEqual((self.root / "launches").read_text(), "queued\n")

    def test_claim_without_return(self):
        pin = self.queue()
        folder = self.peer.tmp / "owner workspace.verify-queue"
        (folder / (pin + ".claimed")).mkdir()
        self.assertEqual(self.status()[0]["status"], "claimed")
        self.assertIn("waiting, running or interrupted", self.command("status", pin))
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertFalse((self.root / "launches").exists())

    def test_release_refusal(self):
        pin = self.queue()
        with (self.root / "scripts/verify-terminal").open("a") as f:
            f.write("# release changed\n")
        self.command("watch", "0", code=2)
        self.assertEqual(self.status()[0]["status"], "refused")
        result = self.command("status", pin)
        self.assertIn("Release check failed", result)
        self.assertIn("Reservation spent", result)
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertFalse((self.root / "launches").exists())

    def test_intervening_note(self):
        pin = self.queue()
        self.peer.drive("1\n3\nChanged context\nyes\nq\n")
        self.assertEqual(self.status()[0]["status"], "changed")
        self.command("watch", "0", code=2)
        self.assertIn("Review eligibility or history check failed", self.command("status", pin))
        self.assertEqual(self.status()[0]["status"], "refused")
        self.assertFalse((self.root / "launches").exists())

    def test_markers_are_not_evidence(self):
        pin = self.queue()
        folder = self.peer.tmp / "owner workspace.verify-queue"
        path = folder / (pin + ".json")
        ticket = json.loads(path.read_bytes())
        path.write_text(json.dumps(dict(ticket, expires="1000000000")))
        self.assertEqual(self.status()[0]["status"], "expired")
        (folder / (pin + ".finished")).mkdir()
        self.assertEqual(self.status()[0]["status"], "inspect")
        result = self.command("status", pin)
        self.assertNotIn("recorded", result)
        self.assertIn("inspect", result)
        self.assertIn("Do not retry", result)
        path.write_text(json.dumps(dict(ticket, review="a"*64)))
        self.assertEqual(self.status(), [])
        self.assertIn("No linked verification", self.command("status", pin))
        path.write_text(json.dumps(dict(ticket, review="")))
        self.assertEqual(self.status(), [])
        path.write_text("{}")
        self.assertIsNone(self.status())
        self.assertEqual(self.peer.call("history", self.store, "label"), [])

    def test_deferred(self):
        self.peer.drive("1\n4\nyes\nq\n")
        self.command("queue", "label", code=2)
        self.assertFalse((self.root / "launches").exists())


if __name__ == "__main__":
    unittest.main()
