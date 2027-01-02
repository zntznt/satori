"""Exercise the release and supervisor with an isolated substitute for codex-box.
No real home, login, native Codex, model, network, or production bypass flag.
"""
from hashlib import sha256
import json
import shutil
import subprocess as sp
import time
import unittest

import coding_guard
import connection

CLI = coding_guard.CLI


class Live(unittest.TestCase):
    call = coding_guard.Guard.call
    prepare = coding_guard.Guard.prepare
    plan = coding_guard.Guard.plan
    approve = coding_guard.Guard.approve

    def setUp(self):
        coding_guard.Guard.setUp(self)
        self.job = self.tmp / "live"
        self.job.mkdir(mode=0o700)
        self.file = self.base / "label.js"
        self.file.write_text("export const label = 'draft';\n")
        order = self.tmp / "order"
        order.write_text(json.dumps(dict(file="label.js", objective="Rename draft",
                                         constraints="Keep exports", acceptance="Use pending")))
        self.task = self.call("assign-coding", self.base, "label", order)
        self.assignment.write_text(json.dumps(self.task))
        self.prepare("native")
        self.args[0] = self.job
        self.flags[0] = "--live-once-no-extra-charges"
        self.path = self.job / "coding-consent.json"
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        self.launcher = scripts / "check-codex"
        (self.tmp / "satori").symlink_to(CLI)
        shutil.copy(CLI.parent / "scripts/check-codex", self.launcher)
        for name in ("scripts/codex-capacity", "bwrap"):
            f = self.tmp / name
            f.write_text("#!/bin/sh\nexit 0\n")
            f.chmod(0o700)
        self.env = dict(HOME=str(self.tmp), PATH=f"{self.tmp}:/usr/bin:/bin")
        self.wire = self.tmp / "wire"

    def fixture(self, mode="ok"):
        consent = self.approve()["consent"]
        self.cmd = [self.launcher, "--submit-contained", *self.cmd[1:]]
        self.assertEqual(self.cmd[-1], consent)
        self.fake_peer(mode)

    def fake_peer(self, mode, task_id="label", after="pending", before="draft", transform=None):
        setup = connection.replies("/work")
        if mode == "quota":
            setup[3]["rateLimits"]["primary"]["usedPercent"] = 97
        frames = connection.frames(connection.replies("/work") + setup[2:4])
        tags = dict(threadId="private-thread", turnId="t1")
        edit = dict(id=task_id, before=before, after=after, evidence="Not run")
        if mode == "invalid":
            edit["before"] = "missing"
        item = dict(type="agentMessage", text=json.dumps(edit), id="m")
        events = [dict(id=5, result=dict(turn=dict(id="t1", status="inProgress"))),
                  dict(method="item/completed", params=dict(tags, item=item)),
                  dict(method="turn/completed", params=dict(threadId="private-thread",
                                                            turn=dict(id="t1", status="completed")))]
        if mode == "start_error":
            events = [dict(id=5, error=dict(message="PRIVATE"))]
        elif mode == "after_ack":
            events = events[:1]
        elif mode == "large":
            item["text"] = "x"*4097
        elif mode in ("terminal_failed", "interrupted", "wrong_turn"):
            events.pop(1)
            events[-1]["params"]["turn"] = dict(id="wrong" if mode == "wrong_turn" else "t1",
                status="failed" if mode == "terminal_failed" else "interrupted")
        elif mode == "failed":
            events[-1]["params"]["turn"]["status"] = "failed"
        elif mode == "bad_schema":
            item["text"] = "PRIVATE"
        elif mode == "double":
            events.insert(2, events[1])
        if mode == "ok":
            counts = dict(totalTokens=120, inputTokens=80, outputTokens=40,
                          reasoningOutputTokens=0, cachedInputTokens=0)
            events.insert(2, dict(method="thread/tokenUsage/updated",
                                  params=dict(tags, tokenUsage=dict(total=counts, last=counts))))
        if transform is not None:
            events = transform(events)
        peer = self.tmp / "scripts/codex-box"
        peer.write_text(f"""#!/usr/bin/python3 -I
import json, sys, time, os
assert sys.argv[1] == "--subscription"
print({frames!r}, end="", flush=True)
with open(os.environ["HOME"]+"/wire","w") as log:
    for line in sys.stdin:
        log.write(line)
        log.flush()
        if json.loads(line)["method"] == "turn/start":
            if {mode!r} == "stall": time.sleep(30)
            if {mode!r} == "lost": sys.exit(0)
            for event in {events!r}: print(json.dumps(event),flush=True)
            if {mode!r} == "after_ack": sys.exit(0)
if {mode!r} == "unclean": sys.exit(1)
""")
        peer.chmod(0o700)

    def run_job(self, code):
        r = sp.run(self.cmd, env=self.env, capture_output=True, timeout=12)
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertNotIn(b"export const", r.stdout+r.stderr)

    def status(self, code=3):
        result = self.call("dispatch-status", self.job, code=code)
        self.assertEqual(result["mode"], "live")
        self.assertFalse(result["retry"])
        return result

    def owner_session(self, lines):
        result = sp.run([CLI, "workspace", self.store], input=lines.encode(), timeout=10,
                        env={}, capture_output=True, check=True)
        return result.stdout.decode()

    def wizard(self, mode="ok"):
        self.fake_peer(mode)
        self.profile.write_text(json.dumps(self.settings))
        self.store = self.tmp / "owner workspace"
        self.store.mkdir(mode=0o700)
        self.saved = self.tmp / "owner workspace.jobs"
        self.saved.mkdir(mode=0o700)
        (self.saved / ".codex.json").write_text(json.dumps(dict(
            model=self.model, harness=str(self.tool), profile=str(self.profile))))
        self.job = self.saved / "label/job"
        self.release = self.tmp / "satori"
        self.release.unlink()
        shutil.copy(CLI, self.release)
        bin_dir = self.tmp / ".local/bin"
        bin_dir.mkdir(parents=True)
        shutil.copy(self.tmp / "bwrap", bin_dir)
        self.create = f"c\nlabel\n{self.base}\nlabel.js\nRename draft\nKeep exports\nUse pending\n60\nyes\n"
        self.submit = "j\nlabel\nd\nsend label\n"

    def drive(self, lines):
        r = sp.run([self.release, "workspace", self.store], input=lines.encode(), timeout=15,
                   cwd=self.tmp, env=self.env, capture_output=True)
        self.assertEqual(r.returncode, 0, (r.stdout[-500:], r.stderr[-500:]))
        return (r.stdout + r.stderr).decode()

    def revision(self, owner=False, after="in review"):
        self.wizard()
        self.drive(self.create + self.submit)
        self.child = self.saved / "label-rev/job"
        self.revise = "j\nlabel-rev\nd\nsend label-rev\n"
        self.feedback = "Be specific about the status"
        if owner:
            self.drive("1\n3\nprivate note\nyes\n2\n" + self.feedback + "\nyes\nq\n")
        cmd = "j\nlabel\nf\n" + ("" if owner else self.feedback + "\n") + "60\nyes\nq\n"
        self.assertIn("Saved label-rev.", self.drive(cmd))
        self.assertFalse((self.child / "coding-consent.json").exists())
        self.fake_peer("ok", "label-rev", after)

    def test_revision_owner(self):
        self.revision(owner=True)
        original = (self.job / "inbox/proposal.json").read_bytes()
        out = self.drive(self.revise + "q\n")
        self.assertIn("Recorded change request", out)
        self.assertIn("Registered label-rev.", out)
        sent = self.wire.read_bytes()
        task = json.loads(json.loads(sent.splitlines()[-1])["params"]["input"][0]["text"])
        context = task["revision"]
        self.assertEqual(task["source"], self.file.read_text())
        self.assertIn("pending", context["previous_edit"]["after"])
        self.assertEqual(context["feedback"], self.feedback)
        self.assertEqual(context["proposal"], sha256(original).hexdigest())
        self.assertEqual(len(context["request"]), 64)
        self.assertNotIn(b"private note", sent)
        self.assertNotIn(str(self.tmp).encode(), sent)
        self.assertIn("in review", json.loads((self.child / "inbox/proposal.json").read_bytes())["replacement"])
        self.assertEqual(original, (self.job / "inbox/proposal.json").read_bytes())
        self.assertIn("Revision slot label-rev already exists", self.drive("j\nlabel\nq\n"))
        self.assertEqual(self.wire.read_bytes(), sent)
        self.assertIn("Revision of label", self.drive("1\nq\n"))
        self.file.write_text("later change")
        groups = self.call("briefing", self.store)
        report = sp.check_output([CLI, "work", "briefing", self.store], text=True, timeout=10)
        self.assertEqual(report.count("The checkout changed"), 1)
        self.assertNotIn("private note", report)
        self.assertNotIn("private note", json.dumps(groups))
        group, = groups
        self.assertEqual((group["root"], group["section"]), ("label", "blocked"))
        self.assertEqual({r["situation"]["id"] for r in group["reviews"]}, {"label", "label-rev"})
        self.assertEqual(self.wire.read_bytes(), sent)
        (self.child / "revision.json").write_text("{}")
        self.assertEqual(len(self.call("briefing", self.store)), 2)
        self.assertIn("error", self.call("situation", self.store, "label-rev", code=2))

    def test_revision_reviewer(self):
        self.revision()
        self.assertEqual(self.call("history", self.store, "label"), [])
        self.assertIn("Registered label-rev.", self.drive(self.revise))
        self.assertEqual(self.call("history", self.store, "label"), [])
        self.assertIn("draft", self.file.read_text())

    def test_revision_reject_repeat(self):
        self.revision(after="pending")
        self.drive(self.revise)
        self.assertTrue((self.child / "live-usage.json").exists())
        self.assertFalse((self.store / "label-rev.json").exists())
        self.assertNotIn("Type send", self.drive(self.revise))

    def test_revision_stale(self):
        self.revision()
        receipt = self.job / "live-ready.json"
        raw = receipt.read_bytes()
        receipt.write_bytes(raw + b" ")
        self.assertIn("Parent review changed", self.drive(self.revise))
        receipt.write_bytes(raw)
        self.drive("1\n1\nActually keep this\nyes\nq\n")
        self.assertIn("Parent review changed", self.drive(self.revise))
        self.assertFalse((self.child / "coding-consent.json").exists())

    def recipe_case(self):
        self.wizard()
        self.drive(self.create + self.submit)
        self.recipe_path = self.tmp / "review.json"
        self.recipe = dict(version="verification-recipe-v1", id="labels-v1",
                           files=["package.blood"], groups=[],
                           checks=[dict(kind="inspect", capability="labels-v1")],
                           limits=dict(seconds_per_side=10, memory_mib=128,
                                       cpu_count=1, output_bytes_per_side=2048),
                           requested=dict(build=False, run_tests=False,
                                          network=False, write_checkout=False))

    def preview_recipe(self, code=0, **changes):
        self.recipe_path.write_text(json.dumps(dict(self.recipe, **changes)))
        return self.call("verification-plan", self.store, "label", self.recipe_path, code=code)

    def test_recipe_evidence(self):
        self.wizard()
        (self.base / "src/terminal.blood").write_bytes(self.file.read_bytes())
        self.drive(self.create.replace("label.js", "src/terminal.blood") + self.submit)
        recipe = CLI.parent / "examples/verification/terminal.json"
        for name in json.loads(recipe.read_bytes())["files"]:
            path = self.base / name
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(CLI.parent / name, path)
        args = (self.store, "label")
        show = ("verification-evidence", *args)
        self.assertEqual(self.call(*show), [])
        preview = self.call("verification-plan", *args, recipe)
        auto = ("verification-eligibility", *args, recipe)
        eligible = self.call(*auto)
        self.assertFalse(eligible["authorized"])
        self.assertEqual(eligible["plan"], preview["digest"])
        self.assertEqual(eligible["history"], sha256(b"[]").hexdigest())
        run = self.tmp / "verification"
        run.mkdir(mode=0o700)
        stage = (*args, recipe, preview["digest"], run)
        self.call("verification-stage", *stage)
        grant, tools = "a"*64, "b"*64
        record = ("verification-record", *stage, grant, tools)
        (run / "claim").write_text(grant + "\n" + tools + "\n" + preview["digest"] + "\n")
        for side in ("before", "after"):
            log = b"untrusted marker: ALL PASSED\n"
            (run / (side + ".log")).write_bytes(log)
            result = dict(build="passed", terminal="passed", hosted="failed",
                          manual="passed" if side == "after" else "failed",
                          log_sha256=sha256(log).hexdigest())
            path = run / (side + ".result")
            path.write_text(json.dumps(result))
            if side == "before":
                self.call(*record, code=2)
        self.call(*record[:-2], "c"*64, tools, code=2)
        self.call(*record[:-1], "d"*64, code=2)
        for change in (dict(build="failed"), dict(manual="skipped"),
                       dict(hosted="approved"), dict(log_sha256="d"*64)):
            path.write_text(json.dumps(dict(result, **change)))
            self.call(*record, code=2)
        path.write_text(json.dumps(result))
        target = run / "after/src/terminal.blood"
        original = target.read_bytes()
        target.write_bytes(b"wrong")
        self.call(*record, code=2)
        target.write_bytes(original)
        self.assertEqual(self.call(*show), [])
        receipt = self.call(*record)
        self.call(*auto, code=2)
        self.call(*record, code=2)
        shutil.rmtree(run)
        history = self.call(*show)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["plan"], preview["digest"])
        self.assertEqual(history[0]["before"]["manual"], "failed")
        self.assertEqual(history[0]["after"], result)
        self.assertNotIn("untrusted marker", json.dumps(history))
        self.assertEqual(self.call("verification-plan", *args, recipe), preview)
        sent = self.wire.read_bytes()
        child = self.saved / "label-rev"
        out = self.drive("1\ne\nq\n")
        self.assertIn("Manual wording: failed -> passed", out)
        self.assertIn("Hosted wording (runtime, simulated peer): failed -> failed", out)
        self.assertNotIn("untrusted marker", out)
        choose = "j\nlabel\ne\n1\n"
        cancel = self.drive(choose + "60\nno\nq\n")
        self.assertIn("Do not promise a scope comparison", cancel)
        self.assertIn("Preserve the passing manual explanation", cancel)
        self.assertFalse(child.exists())
        self.assertEqual(self.wire.read_bytes(), sent)
        self.assertEqual(self.call("history", *args), [])
        tracking = self.tmp / "owner workspace.integration"
        tracking.mkdir(mode=0o700)
        review = preview["plan"]["review"]
        observed = tracking / (review + ".json")
        status = dict(review=review, proposal=preview["plan"]["proposal"], state="committed", reason="",
                      branch="satori/label-" + review[:12], destination="feat/test",
                      commit="c"*64, observed_unix=int(time.time()))
        observed.write_text(json.dumps(status))
        row = self.call("situation", *args)["situation"]
        self.assertEqual(row["integration"], dict(status, tip="", target_state=""))
        self.assertEqual(row["attention"], "needs_review")
        self.assertIn("Integration: committed", self.drive("1\nq\n"))
        merge = tracking / (review + ".merge.json")
        assessment = dict(observation=sha256(json.dumps(status, separators=(",", ":")).encode()).hexdigest(),
                          history=sha256(b"[]").hexdigest(), tip="a"*64, tree="b"*64,
                          plan=preview["digest"], result="ready")
        merge.write_text(json.dumps(assessment))
        row = self.call("situation", *args)["situation"]
        self.assertEqual(row["readiness"], assessment)
        self.assertEqual(row["attention"], "needs_review")
        self.assertIn("merge: ready", self.drive("1\nq\n"))
        merge.write_text(json.dumps(dict(assessment, result="reverify")))
        self.assertIn("merge: reverify", self.drive("b\nq\n").split("Owner workspace  /  Blocked")[-1])
        merge.write_text(json.dumps(dict(assessment, history="0"*64)))
        self.assertIsNone(self.call("situation", *args)["situation"]["readiness"])
        observed.write_text(json.dumps(dict(status, proposal="f"*64)))
        row = self.call("situation", *args)["situation"]
        self.assertEqual(row["integration"]["state"], "blocked")
        self.assertEqual(row["attention"], "needs_review")
        self.assertIn("Integration: blocked", self.drive("b\nq\n").split("Owner workspace  /  Blocked")[-1])
        checkout = self.base / "src/terminal.blood"
        before = checkout.read_bytes()
        checkout.write_bytes(original)
        observed.write_text(json.dumps(status))
        self.assertEqual(self.call("situation", *args, code=3)["situation"]["attention"], "resolve_blocker")
        observed.write_text(json.dumps(dict(status, state="merged")))
        # Legacy ancestry alone cannot confirm a destination.
        self.assertEqual(self.call("situation", *args, code=3)["situation"]["attention"], "resolve_blocker")
        merged = dict(status, state="merged", tip="d"*64, target_state="exact")
        observed.write_text(json.dumps(merged))
        checkout.write_bytes(before)  # the assignment was a private snapshot
        closed = self.call("situation", *args)
        row = closed["situation"]
        self.assertEqual((row["health"], row["attention"], row["eligible"]), ("current", "completed", []))
        group, = self.call("briefing", self.store)
        self.assertEqual(group["section"], "completed")
        self.assertIn("failed -> failed", group["reviews"][0]["historical_checks"])
        self.assertEqual(closed["decision"]["next"], row["next"])
        self.assertEqual(closed["decision"]["status"], "completed")
        self.assertIn("No action needed", self.drive("1\nq\n"))
        self.assertNotIn("Integration: merged", self.drive("b\nq\n").split("Owner workspace  /  Blocked")[-1])
        self.call("preview-intervention", *args, "defer", "later", code=2)
        self.call("verification-plan", *args, recipe, code=2)
        for content in (b"later edit", original, b""):
            checkout.write_bytes(content)
            row = self.call("situation", *args)["situation"]
            self.assertEqual(row["attention"], "completed")
        observed.write_text(json.dumps(dict(merged, target_state="changed")))
        row = self.call("situation", *args)["situation"]
        self.assertEqual(row["attention"], "completed")
        self.assertIn("not been verified", row["next"])
        checkout.write_bytes(original)
        for target in ("original", "unavailable"):
            observed.write_text(json.dumps(dict(merged, target_state=target)))
            row = self.call("situation", *args, code=3)["situation"]
            self.assertEqual(row["attention"], "resolve_blocker")
            self.assertEqual(row["eligible"], [])
            self.assertIn("Integration: merged", self.drive("b\nq\n").split("Owner workspace  /  Blocked")[-1])
        for invalid in (dict(tip="bad"), dict(target_state="unknown")):
            observed.write_text(json.dumps(dict(merged, **invalid)))
            row = self.call("situation", *args, code=3)["situation"]
            self.assertEqual(row["integration"]["state"], "blocked")
        checkout.write_bytes(before)
        observed.unlink()
        root = self.tmp / "owner workspace.verification" / preview["plan"]["review"]
        evidence = root / (receipt["evidence"] + ".json")
        original_record = evidence.read_bytes()
        evidence.write_bytes(evidence.read_bytes().replace(b"failed", b"passed"))
        self.call(*show, code=2)
        self.assertIn("Comparison evidence unavailable", self.drive("1\nq\n"))
        self.assertNotIn("[E] Use failed checks", self.drive("j\nlabel\nb\nq\n"))
        evidence.write_bytes(original_record)
        self.assertIn("Saved label-rev.", self.drive(choose + "60\nyes\nq\n"))
        context = json.loads((child / "job/revision.json").read_bytes())
        self.assertIn("Do not promise a scope comparison", context["feedback"])
        self.assertEqual(context["request"], "")
        self.assertNotIn("untrusted marker", context["feedback"])
        self.assertNotIn(preview["digest"], context["feedback"])
        self.assertFalse((child / "job/coding-consent.json").exists())
        self.assertEqual(self.call("history", *args), [])
        self.assertEqual(self.wire.read_bytes(), sent)

    def test_recipe_stage(self):
        self.recipe_case()
        preview = self.preview_recipe()
        dest = self.tmp / "stage"
        dest.mkdir(mode=0o700)

        def stage(pin, directory=dest, code=2):
            return self.call("verification-stage", self.store, "label", self.recipe_path,
                             pin, directory, code=code)

        pin = preview["digest"]
        stage("0" * 64)
        stage(pin, self.store)
        stage(pin, self.base)
        dest.chmod(0o755)
        stage(pin)
        dest.chmod(0o700)
        companion = self.base / "package.blood"
        original = companion.read_bytes()
        companion.write_bytes(original + b" ")
        stage(pin)
        companion.write_bytes(original)
        self.assertEqual(list(dest.iterdir()), [])
        result = stage(pin, code=0)
        self.assertEqual(result, dict(status="staged", digest=pin, authorized=False,
                                      executed=False, verified=False))
        self.assertEqual(sha256((dest / "plan.json").read_bytes()).hexdigest(), pin)
        for side in ("before", "after"):
            for entry in preview["plan"]["inputs"]:
                path = dest / side / entry["file"]
                self.assertEqual(sha256(path.read_bytes()).hexdigest(), entry[side])
                self.assertEqual(path.stat().st_nlink, 1)
        stage(pin)
        self.assertEqual(preview, self.preview_recipe())

    def test_recipe_plan(self):
        self.recipe_case()
        def snapshot():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.tmp.rglob("*")
                    if p.is_file() and p != self.recipe_path}
        before = snapshot()
        result = self.preview_recipe()
        self.assertEqual(result, self.preview_recipe())
        self.assertEqual(before, snapshot())
        self.assertEqual(result["status"], "preview")
        self.assertFalse(result["authorized"] or result["executed"] or result["verified"])
        self.assertEqual(result["runner"], "unresolved")
        plan = result["plan"]
        self.assertEqual(plan["recipe_digest"], sha256(self.recipe_path.read_bytes()).hexdigest())
        draft = (self.job / "inbox/proposal.json").read_bytes()
        self.assertEqual(plan["proposal"], sha256(draft).hexdigest())
        self.assertEqual([v["file"] for v in plan["inputs"]], ["label.js", "package.blood"])
        for side in ("before", "after"):
            manifest = ""
            for v in plan["inputs"]:
                data = (self.base / v["file"]).read_bytes()
                if side == "after" and v["file"] == "label.js":
                    data = json.loads(draft)["replacement"].encode()
                self.assertEqual(v[side], sha256(data).hexdigest())
                manifest += f"{v['file']} {v[side]}\n"
            self.assertEqual(plan[side + "_tree"], sha256(manifest.encode()).hexdigest())
        self.assertNotEqual(plan["before_tree"], plan["after_tree"])
        self.assertNotEqual(self.preview_recipe(limits=dict(self.recipe["limits"], cpu_count=2))["digest"],
                            result["digest"])
        (self.base / "unrelated").write_text("excluded")
        self.assertEqual(self.preview_recipe(), result)
        (self.base / "package.blood").write_text("changed")
        self.assertNotEqual(self.preview_recipe()["digest"], result["digest"])
        self.file.write_text("stale")
        self.preview_recipe(2)

    def test_recipe_restrictions(self):
        self.recipe_case()
        effects = self.recipe["requested"]
        limits = self.recipe["limits"]
        for change in [dict(version="unknown"), dict(command="echo"), dict(authorized=True),
                       dict(checks=[]), dict(checks=self.recipe["checks"] * 2),
                       dict(checks=[dict(kind="inspect", capability="../bad")]),
                       dict(checks=[dict(kind="inspect", capability="ok", args=[])]),
                       dict(checks=[dict(kind="shell", capability="ok")]),
                       dict(checks=[dict(kind="test", capability="ok")]),
                       dict(requested=dict(effects, network=True)),
                       dict(requested=dict(effects, write_checkout=True)),
                       dict(requested=dict(effects, build=True)),
                       dict(limits=dict(limits, cpu_count=0)),
                       dict(limits=dict(limits, seconds_per_side=1801)),
                       dict(limits=dict(limits, memory_mib=-1)),
                       dict(limits=dict(limits, output_bytes_per_side=1048577))]:
            with self.subTest(change=change):
                self.preview_recipe(2, **change)
        self.assertFalse((self.job / "inbox/authorization.json").exists())

    def test_recipe_files(self):
        self.recipe_case()
        (self.base / "link").symlink_to(self.file)
        (self.base / "alias").symlink_to(self.base / "src")
        (self.base / "hard").hardlink_to(self.base / "package.blood")
        (self.base / "big").write_bytes(b"x" * 1048577)
        for name in ["missing", "../outside", ".env", "/tmp/bad", "link", "big",
                     "hard", "alias/terminal.blood", "src/../label.js"]:
            with self.subTest(name=name):
                self.preview_recipe(2, files=[name])
        src = dict(directory="src", suffix=".blood")
        self.preview_recipe(2, files=["src/work.blood"], groups=[src])
        self.preview_recipe(2, files=[], groups=[dict(src, directory="alias")])
        self.preview_recipe(2, files=[], groups=[dict(src, suffix=".absent")])
        self.preview_recipe(2, files=[], groups=[src, src])
        self.preview_recipe(2, files=["label.js", "label.js"])
        first = self.preview_recipe(files=["label.js"], groups=[src])
        (self.base / "src/extra.blood").write_text("extra")
        self.assertNotEqual(self.preview_recipe(files=["label.js"], groups=[src])["digest"], first["digest"])
        (self.job / "live-ready.json").write_text("{}")
        self.preview_recipe(2, files=[])

    def test_recipe_linked_draft(self):
        self.revision()
        self.drive(self.revise)
        recipe = CLI.parent / "examples/verification/terminal.json"
        for name in json.loads(recipe.read_bytes())["files"]:
            dest = self.base / name
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(CLI.parent / name, dest)
        result = self.call("verification-plan", self.store, "label-rev", recipe)
        self.assertEqual(result["plan"]["review"], json.loads((self.store / "label-rev.json").read_bytes())["revision"])
        self.assertEqual(result["plan"]["target"], "label.js")
        self.assertFalse(result["authorized"])
        self.call("authorize", self.base, self.saved / "label-rev/assignment.json",
                  result["plan"]["proposal"], str(self.expiry), self.child / "inbox", code=2)

    def test_menu_roundtrip(self):
        self.wizard()
        self.assertIn("Saved label", self.drive(self.create + "q\n"))
        self.assertFalse(self.wire.exists())
        out = self.drive(self.submit + "1\nv\nq\n")
        for message in ("Frozen source", "export const label", "one live contained Codex turn",
                        "Registered label", "needs_review", "120 tokens reported", "pending"):
            self.assertIn(message, out, out[-700:])
        sent = self.wire.read_bytes()
        self.assertEqual(sent.count(b'"method":"turn/start"'), 1)
        task = json.loads(json.loads(sent.splitlines()[-1])["params"]["input"][0]["text"])
        self.assertEqual(task["source"], self.file.read_text())
        self.assertEqual(task["assignment"]["objective"], "Rename draft")
        self.assertNotIn("Type send", self.drive("j\nlabel\nq\n"))
        self.assertEqual(self.wire.read_bytes(), sent)

    def test_menu_cancel_and_drift(self):
        self.wizard()
        self.assertIn("Cancelled", self.drive(self.create.replace("yes\n", "no\n")))
        self.assertFalse(self.job.exists())
        self.drive(self.create)
        self.assertIn("Name already used", self.drive(self.create))
        for answer in ("yes", "send other", ""):
            out = self.drive(f"j\nlabel\nd\n{answer}\nq\n")
            self.assertIn("Cancelled. No approval", out)
            self.assertFalse((self.job / "coding-consent.json").exists())
        self.file.write_text("changed")
        self.assertIn("No dispatch", self.drive(self.submit))
        self.assertFalse(self.wire.exists())

    def test_menu_page_and_profile(self):
        self.wizard()
        self.file.write_text("a" * 2047 + "é\n" + "export const label = 'draft';\n")
        self.drive(self.create)
        out = self.drive("j\nlabel\nd\nb\nq\n")
        self.assertIn("Enter for more", out)
        self.assertNotIn("Type send", out)
        self.assertFalse(self.wire.exists())
        out = self.drive("j\nlabel\nd\n\nno\nq\n")
        self.assertIn("é", out)
        self.assertIn("Type send label", out)
        self.assertIn("time limit: 80s", out)
        self.profile.write_text("{}")
        self.assertIn("Could not bind", self.drive(self.submit))
        self.assertFalse(self.wire.exists())

    def test_menu_recover_review(self):
        self.wizard()
        self.drive(self.create + self.submit)
        entry = self.store / "label.json"
        entry.unlink()  # simulate completion without registry publication
        self.drive("j\nlabel\nno\nq\n")
        self.assertFalse(entry.exists())
        self.assertIn("Registered label", self.drive("j\nlabel\nyes\nq\n"))
        self.assertTrue(entry.exists())
        self.assertEqual(self.wire.read_bytes().count(b'"method":"turn/start"'), 1)

    def test_menu_spent(self):
        self.wizard("lost")
        self.assertIn("ack/eof", self.drive(self.create + self.submit))
        self.assertIn("ack/eof", self.drive("j\nlabel\nq\n"))
        self.assertTrue((self.job / "live-turn.json").exists())
        self.assertFalse((self.store / "label.json").exists())
        self.assertNotIn("Type send", self.drive(self.submit))

    def test_workspace(self):
        self.fixture()
        self.run_job(0)
        self.store = self.tmp / "owner-store"
        self.store.mkdir(mode=0o700)
        def snapshot():
            return {p: p.read_bytes() for p in self.job.rglob("*") if p.is_file()}
        before = snapshot()
        out = self.owner_session(f"l\n{self.job}\nr\nb\n+\ndraft\n{self.job}\nyes\n1\nv\ne\nq\n")
        for text in ("Draft returned", "Registered draft", "needs_review",
                     "Codex | fixture-model", "120 tokens reported", "billing unresolved",
                     "export const label = 'draft'", "export const label = 'pending'"):
            self.assertIn(text, out)
        self.assertNotIn("Plan scope check", out)
        self.call("preview-intervention", self.store, "draft", "plan_scope_check", "1:1", code=2)
        self.assertIn("Recorded. No worker contacted.", self.owner_session("1\n2\nMore specific please\nyes\nq\n"))
        again = self.owner_session("a\n1\nh\nq\n")
        self.assertIn("answered", again)
        self.assertIn("More specific please", again)
        self.assertEqual(before, snapshot())

    def test_retire_review(self):
        self.wizard()
        self.drive(self.create + self.submit)
        args = (self.store, "label")
        source = self.file.read_bytes()
        sent = self.wire.read_bytes()
        reason = "Replaced by a different approach"
        action = (*args, "retire", reason)
        self.call("preview-intervention", *action, code=2)
        self.file.write_text("later change")
        self.call("preview-intervention", *args, "retire", "  ", code=2)
        self.assertIn("Retire review", self.drive("1\n2\nNot yet\nno\nq\n"))
        preview = self.call("preview-intervention", *action)["receipt"]
        self.assertEqual(preview["action"]["attention"], "retired")
        self.assertEqual(self.call("history", *args), [])
        token = preview["token"]
        self.file.write_bytes(source)
        self.call("intervene", *action, token, code=2)
        self.file.write_text("later change")
        tracked = self.tmp / "owner workspace.integration"
        tracked.mkdir(mode=0o700)
        observation = tracked / (preview["action"]["revision"] + ".json")
        observation.write_text("{}")
        self.call("intervene", *action, token, code=2)
        observation.unlink()
        self.call("intervene", *args, "retire", "different", token, code=2)
        self.assertIn("Recorded. No worker contacted.", self.drive("1\n2\n" + reason + "\nyes\nq\n"))
        self.assertEqual(self.call("intervene", *action, token)["status"], "already_recorded")
        self.assertEqual(self.call("history", *args), [preview])
        row = self.call("situation", *args)
        self.assertEqual(row["decision"]["status"], "retired")
        self.assertEqual(row["situation"]["eligible"], [])
        self.assertEqual(row["situation"]["health"], "stale")
        self.assertIn("No matches", self.drive("b\nq\n"))
        self.assertEqual(self.call("briefing", self.store)[0]["section"], "retired")
        observation.write_text("{}")
        self.assertEqual(self.call("situation", *args, code=3)["situation"]["attention"], "resolve_blocker")
        observation.unlink()
        self.file.write_bytes(source)
        self.assertEqual(self.call("situation", *args)["situation"]["attention"], "retired")
        self.call("preview-intervention", *args, "keep_draft", "again", code=2)
        self.call("preview-intervention", *args, "resume", code=2)
        self.assertEqual(self.wire.read_bytes(), sent)

    def test_retire_one_revision(self):
        self.revision(owner=True)
        self.drive(self.revise)
        self.file.write_text("later change")
        args = (self.store, "label", "retire", "superseded")
        receipt = self.call("preview-intervention", *args)["receipt"]
        self.call("intervene", *args, receipt["token"])
        group, = self.call("briefing", self.store)
        self.assertEqual(group["section"], "blocked")
        self.assertEqual([r["situation"]["attention"] for r in group["reviews"]],
                         ["retired", "resolve_blocker"])
        self.assertEqual(self.call("history", self.store, "label-rev"), [])
        self.assertEqual(self.call("history", self.store, "label")[-2]["action"]["kind"], "request_changes")

    def test_workspace_evidence(self):
        self.fixture()
        self.run_job(0)
        self.store = self.tmp / "owner-store"
        self.store.mkdir(mode=0o700)
        self.call("register", self.store, "draft", self.job)
        args = [self.store, "draft", "keep_draft", "Clearer"]
        receipt = self.call("preview-intervention", *args)["receipt"]
        self.file.write_text("changed")
        self.call("intervene", *args, receipt["token"], code=2)
        self.assertEqual(self.call("situations", self.store)[0]["health"], "stale")
        self.file.write_text("export const label = 'draft';\n")
        for name in ("guard-end", "live-usage", "live-ready", "live-draft", "inbox/proposal",
                     "coding-consent", "guard-seal", "live-turn"):
            path = self.job / (name + ".json")
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            self.assertEqual(self.call("situations", self.store)[0]["health"], "invalid", name)
            self.call("intervene", *args, receipt["token"], code=2)
            path.write_bytes(original)
        self.call("intervene", *args, receipt["token"])
        self.assertEqual(self.call("situations", self.store)[0]["attention"], "answered")

    def test_success(self):
        self.fixture()
        self.run_job(0)
        self.assertFalse((self.job / "live-failure.json").exists())
        self.assertEqual(self.status(0)["status"], "review")
        sent = self.wire.read_bytes().splitlines()
        self.assertEqual([json.loads(x)["method"] for x in sent].count("turn/start"), 1)
        seal = json.loads((self.job / "guard-seal.json").read_bytes())
        self.assertEqual(sha256(sent[-1]).hexdigest(), seal["request"])
        proposal = self.job / "inbox/proposal.json"
        self.assertEqual(json.loads(proposal.read_bytes())["replacement"], "export const label = 'pending';\n")
        self.assertIn("draft", self.file.read_text())
        self.assertTrue(self.status(0)["accounting_unresolved"])
        usage = json.loads((self.job / "live-usage.json").read_bytes())
        self.assertEqual((usage["meter"], usage["reported_tokens"]), ("reported", 120))
        old = self.file.read_bytes()
        self.file.write_text("stale")
        self.assertEqual(self.status()["status"], "stale")
        self.file.write_bytes(old)
        self.run_job(3)
        self.assertEqual(self.wire.read_bytes().splitlines(), sent)
        proposal.write_text("{}")
        self.assertEqual(self.status()["status"], "inspect")

    def test_wrong_grant(self):
        live = self.plan()
        self.flags[0] = coding_guard.FLAG
        self.call("approve-coding", *self.args, live["digest"], *self.flags, code=2)
        self.fixture()
        self.run_job(3)
        self.assertFalse(self.wire.exists())

    def test_stale(self):
        self.fixture()
        self.file.write_text("changed")
        self.run_job(3)
        self.assertFalse(self.wire.exists())

    def test_rehearsal_cannot_claim_live_grant(self):
        self.fixture()
        self.cmd[1] = "--contained"
        self.run_job(3)
        self.assertFalse(self.wire.exists())
        self.assertFalse((self.job / "coding-guard.json").exists())

    def check_failure(self, mode, phase, reason):
        self.fixture(mode)
        self.run_job(3)
        status = self.status()
        self.assertTrue(status["turn_spent"])
        self.assertTrue(status["accounting_unresolved"])
        self.assertFalse(status["authorized"])
        self.assertIn(f"{phase}/{reason}:", status["next"])
        marker = self.job / "live-failure.json"
        expected = dict(seal=sha256((self.job / "guard-seal.json").read_bytes()).hexdigest(),
                        phase=phase, reason=reason)
        self.assertEqual(json.loads(marker.read_bytes()), expected)
        self.assertFalse(list((self.job / "inbox").iterdir()))
        return marker, expected

    def test_diagnostic_ack_error(self):
        marker, record = self.check_failure("start_error", "ack", "start_error")
        for bad in (dict(record, reason="PRIVATE"), dict(record, seal="0"*64),
                    dict(record, phase="PRIVATE"), dict(record, extra="PRIVATE")):
            marker.write_text(json.dumps(bad))
            status = self.status()
            self.assertIn("Diagnostic unavailable", status["next"])
            self.assertNotIn("PRIVATE", json.dumps(status))
        marker.unlink()
        self.assertIn("Cause unknown", self.status()["next"])

    def test_diagnostic_lost_after_ack(self):
        self.check_failure("after_ack", "events", "eof")

    def test_diagnostic_limit(self):
        self.check_failure("large", "events", "answer_limit")

    def test_diagnostic_completion(self):
        self.check_failure("failed", "events", "completion_invalid")

    def test_diagnostic_bad_schema(self):
        self.check_failure("bad_schema", "proposal", "edit_schema")
        self.assertTrue((self.job / "live-usage.json").exists())

    def test_diagnostic_two_answers(self):
        self.check_failure("double", "events", "duplicate_answer")

    def test_lost(self):
        self.fixture("lost")
        self.run_job(3)
        self.assertTrue(self.status()["turn_spent"])
        self.run_job(3)
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_unclean(self):
        self.fixture("unclean")
        self.run_job(3)
        self.assertIn("handoff not confirmed", self.status()["next"])
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_quota(self):
        self.fixture("quota")
        self.run_job(3)
        self.assertFalse(self.status()["turn_spent"])

    def test_invalid(self):
        self.fixture("invalid")
        self.run_job(3)
        self.assertIn("proposal/edit_rejected", self.status()["next"])
        usage = json.loads((self.job / "live-usage.json").read_bytes())
        self.assertEqual(usage["meter"], "unknown")
        self.assertFalse(list((self.job / "inbox").iterdir()))

    def test_cancel(self):
        self.fixture("stall")
        with sp.Popen(self.cmd, env=self.env, stdout=sp.DEVNULL, stderr=sp.DEVNULL) as p:
            try:
                for _ in range(200):
                    if self.wire.exists() and b"turn/start" in self.wire.read_bytes():
                        break
                    time.sleep(.025)
                self.assertIn(b"turn/start", self.wire.read_bytes())
                self.store = self.tmp / "monitor"
                self.store.mkdir(mode=0o700)
                self.assertIn("waiting for a result", self.owner_session(f"l\n{self.job}\nq\n"))
                self.call("register", self.store, "draft", self.job, code=2)
                self.call("cancel", self.job, code=3)
                self.assertEqual(p.wait(timeout=6), 3)
            finally:
                if p.poll() is None:
                    p.terminate()
        self.assertEqual(self.status()["status"], "cancelled")
        self.assertFalse(list((self.job / "inbox").iterdir()))


if __name__ == "__main__":
    unittest.main()
