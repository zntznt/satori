"""Black-box work checks: real Blood builds, no hosted calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"


class Work(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.tree = self.base / "checkout with spaces"
        self.tree.mkdir()
        shutil.copytree(ROOT / "src", self.tree / "src")
        shutil.copytree(ROOT / "examples/export", self.tree / "examples/export")
        shutil.copyfile(ROOT / "package.blood", self.tree / "package.blood")
        self.run_dir = self.base / "private run"
        self.run_dir.mkdir(mode=0o700)
        self.file = self.base / "brief.json"
        self.env = dict(os.environ)
        for key, tool in (("SATORI_BLOOD", "blood"), ("BLOOD_CC", "clang")):
            self.env[key] = str(Path(self.env.get(key) or shutil.which(tool)).resolve())
        self.pin()

    def invoke(self, *args, code=0):
        p = sp.run([CLI, "work", *args, "--json"], cwd=self.base, env=self.env,
                   capture_output=True, text=True, timeout=125)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def pin(self):
        self.brief = self.invoke("brief", self.tree)
        self.assertEqual(self.brief["expires_unix"], 0)
        self.brief["expires_unix"] = int(time.time()) + 300
        self.file.write_text(json.dumps(self.brief))

    def start(self, code):
        return self.invoke("start", self.file, self.run_dir, code=code)

    def status(self, code):
        return self.invoke("status", self.run_dir, code=code)

    def pair(self, attempts=2, failing=True):
        self.second = self.base / "second"
        shutil.copytree(self.tree, self.second)
        source = self.tree / "src/satori.blood"
        text = source.read_text()
        if failing:
            text = "".join(s for s in text.splitlines(keepends=True)
                           if 'out.push("Candidate:' not in s)
        source.write_text(text + "\n")
        pair = self.invoke("brief", self.tree, self.second)
        self.assertEqual((pair["attempts"], pair["expires_unix"]), (2, 0))
        pair.update(attempts=attempts, expires_unix=int(time.time())+300)
        self.file.write_text(json.dumps(pair))
        return pair

    def auto(self, code=0):
        return self.invoke("run", self.file, self.run_dir, code=code)

    def test_unattended_pair(self):
        self.auto(2)  # single revision is start-only
        self.assertFalse(list(self.run_dir.iterdir()))
        plan = self.pair()
        cmd = [CLI, "work", "run", self.file, self.run_dir, "--json"]
        with sp.Popen(cmd, cwd=self.base, env=self.env, stdout=sp.PIPE) as first:
            other = sp.run(cmd, cwd=self.base, env=self.env, capture_output=True, timeout=250)
            out, _ = first.communicate(timeout=250)
        self.assertEqual((first.returncode, other.returncode), (0, 0), (out, other.stdout))
        self.assertEqual(out, other.stdout)
        result = json.loads(out)
        self.assertEqual(result["plan"], plan)
        self.assertEqual([r["outcome"] for r in result["results"]], ["failed", "passed"])
        self.assertEqual((result["status"], result["spent"], result["remaining"]), ("passed", 2, 0))
        self.assertEqual(result, self.invoke("handoff", self.run_dir))
        records = {p: p.stat().st_mtime_ns for p in self.run_dir.glob("*.json")}
        self.assertEqual(self.auto(), result)
        self.assertEqual(records, {p: p.stat().st_mtime_ns for p in records})

    def test_unattended_blocker(self):
        (self.tree / "src/satori.blood").write_text("invalid Blood")
        self.pair(failing=False)
        result = self.auto(3)
        self.assertEqual((result["status"], result["remaining"]), ("blocked", 1))
        self.assertEqual(self.auto(3), result)
        self.assertFalse((self.run_dir / "work-b.json").exists())

    def test_pair_resume(self):
        plan = self.pair()
        a = self.start(0)
        self.assertEqual(a["plan"], plan)
        self.assertEqual((a["status"], a["spent"], a["remaining"]), ("ready", 1, 1))
        self.assertEqual(a["results"][0]["outcome"], "failed")
        self.assertEqual(self.status(0), a)
        self.file.write_text(json.dumps(dict(plan, expires_unix=plan["expires_unix"]+1)))
        self.auto(2)
        self.assertEqual(self.status(0), a)
        self.file.write_text(json.dumps(plan, sort_keys=True))
        self.env.pop("SATORI_BLOOD")
        self.env.pop("BLOOD_CC")
        self.assertEqual(self.invoke("handoff", self.run_dir), a)
        source = self.second / "src/satori.blood"
        saved = source.read_bytes()
        source.write_bytes(saved+b"\n")
        stale = self.invoke("resume", self.run_dir, code=3)
        self.assertEqual((stale["status"], stale["remaining"]), ("stale", 1))
        self.assertEqual(self.invoke("handoff", self.run_dir, code=3), stale)
        self.assertEqual(self.invoke("resume", self.run_dir, "--wait", "5", code=3)["status"], "stale")
        source.write_bytes(saved)
        away = self.second.rename(self.base / "away")
        wait = [CLI, "work", "resume", self.run_dir, "--wait", "30", "--json"]
        self.invoke("resume", self.run_dir, "--wait", "-1", code=2)
        held = self.invoke("resume", self.run_dir, "--wait", "1", code=3)
        self.assertEqual((held["status"], held["remaining"]), ("timeout", 1))
        stop = self.run_dir / "cancelled"
        with sp.Popen(wait, cwd=self.base, env=self.env, stdout=sp.PIPE) as watcher:
            time.sleep(.4)
            self.assertIsNone(watcher.poll())
            self.assertEqual(self.status(3)["remaining"], 1)
            stop.touch()
            stopped = json.loads(watcher.communicate(timeout=6)[0])
            self.assertEqual((watcher.returncode, stopped["status"]), (3, "cancelled"))
        stop.unlink()
        self.assertFalse((self.run_dir / "work-b.json").exists())
        self.second.symlink_to(away, target_is_directory=True)
        self.assertEqual(self.invoke("resume", self.run_dir, "--wait", "5", code=3)["status"], "stale")
        self.second.unlink()
        away.rename(self.second)
        stop.touch()
        self.assertEqual(self.invoke("resume", self.run_dir, code=3)["status"], "cancelled")
        self.assertEqual(self.auto(3)["status"], "cancelled")
        stop.unlink()
        self.assertFalse((self.run_dir / "work-b.json").exists())
        self.second.rename(away)
        with sp.Popen(wait, cwd=self.base, env=self.env, stdout=sp.PIPE) as first, \
                sp.Popen(wait, cwd=self.base, env=self.env, stdout=sp.PIPE) as second:
            time.sleep(.5)
            self.assertIsNone(first.poll())
            self.assertIsNone(second.poll())
            self.assertFalse((self.run_dir / "work-b.json").exists())
            away.rename(self.second)
            # Compete with the original work run path on the same reservation.
            concurrent = self.auto()
            out, _ = first.communicate(timeout=125)
            other, _ = second.communicate(timeout=125)
        self.assertEqual((first.returncode, second.returncode), (0, 0), (out, other))
        self.assertEqual(out, other)
        final = json.loads(out)
        self.assertEqual((final["status"], final["spent"], final["remaining"]), ("passed", 2, 0))
        self.assertEqual(final, concurrent)
        self.assertEqual(final["results"][0], a["results"][0])
        self.assertEqual(final["results"][1]["outcome"], "passed")
        self.assertEqual(self.invoke("handoff", self.run_dir), final)
        records = {p: p.read_bytes() for p in self.run_dir.glob("*.json")}
        self.assertEqual(self.invoke("resume", self.run_dir), final)
        self.assertEqual(records, {p: p.read_bytes() for p in records})
        text = sp.check_output([CLI, "work", "handoff", self.run_dir], text=True)
        for target in ("before", "after"):
            self.assertIn(plan[target]["revision"], text)
        self.assertIn("2/2 spent", text)
        source.write_bytes(saved+b"\n")
        self.assertEqual(self.status(3)["status"], "stale")
        source.write_bytes(saved)
        # Reconstruct interrupted publication and a broken chain in this private fixture.
        (self.run_dir / "result-b.json").unlink()
        interrupted = self.invoke("resume", self.run_dir, code=3)
        self.assertEqual((interrupted["status"], interrupted["remaining"]), ("reconcile", 0))
        self.assertEqual(self.auto(3), interrupted)
        self.assertEqual(self.invoke("resume", self.run_dir, "--wait", "5", code=3), interrupted)
        self.assertFalse((self.run_dir / "result-b.json").exists())
        (self.run_dir / "result-b.json").write_bytes(records[self.run_dir / "result-b.json"])
        (self.run_dir / "result-a.json").write_bytes(records[self.run_dir / "result-a.json"] + b" ")
        self.invoke("resume", self.run_dir, code=2)

    def test_pair_exhausted(self):
        self.pair(attempts=1, failing=False)
        result = self.auto(3)
        self.assertEqual(result["results"][0]["outcome"], "passed")
        self.assertEqual((result["status"], result["remaining"]), ("exhausted", 0))
        self.assertEqual(self.invoke("resume", self.run_dir, code=3), result)
        self.assertFalse((self.run_dir / "work-b.json").exists())
        (self.run_dir / "result-a.json").unlink()
        self.assertEqual(self.invoke("resume", self.run_dir, code=3)["status"], "reconcile")
        self.assertEqual(self.auto(3)["status"], "reconcile")

    def test_pair_preflight(self):
        self.invoke("brief", self.tree, self.tree, code=2)
        plan = self.pair()
        for delta in (dict(expires_unix=0), dict(attempts=3), dict(check="other"),
                      dict(command="anything"), dict(after=plan["before"])):
            self.file.write_text(json.dumps(dict(plan, **delta)))
            self.start(2)
            self.auto(2)
        self.file.write_text(json.dumps(plan))
        (self.second / "src/satori.blood").write_text("changed")
        self.start(2)
        self.assertFalse(list(self.run_dir.iterdir()))

    def test_before_change_fails_the_same_check(self):
        source = self.tree / "src/satori.blood"
        line = '    out.push("Candidate: ${r.snapshot.files.candidate}\\n")\n'
        self.assertEqual(source.read_text().count(line), 1)
        source.write_text(source.read_text().replace(line, ""))
        self.pin()
        old = self.start(3)
        self.assertEqual(old["status"], "failed")
        self.assertEqual(old["result"]["detail"], "expected one Candidate line")
        self.assertEqual(self.status(3), old)
        self.assertEqual(self.invoke("handoff", self.run_dir, code=3), old)
        self.assertEqual(self.invoke("resume", self.run_dir, code=3), old)
        self.assertEqual(old["remaining"], 0)

    def test_after_change_race_restart_and_drift(self):
        cmd = [CLI, "work", "start", self.file, self.run_dir, "--json"]
        with sp.Popen(cmd, cwd=self.base, env=self.env, stdout=sp.PIPE) as first:
            second = sp.run(cmd, cwd=self.base, env=self.env, capture_output=True, timeout=125)
            out, _ = first.communicate(timeout=125)
        self.assertEqual(sorted([first.returncode, second.returncode]), [0, 2],
                         (out, second.stdout, second.stderr))
        result = json.loads(out if first.returncode == 0 else second.stdout)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["remaining"], 0)
        self.assertEqual(result["claim"]["brief"], self.brief)
        binary = self.run_dir / "build/satori"
        self.assertEqual(result["result"]["binary"], sha256(binary.read_bytes()).hexdigest())
        saved = (self.run_dir / "work-result.json").read_bytes()
        self.file.unlink()
        self.assertEqual(self.status(0), result)
        text = sp.check_output([CLI, "work", "status", self.run_dir], text=True, cwd=self.base)
        self.assertIn("1/1 spent", text)
        self.assertIn(self.brief["revision"], text)
        source = self.tree / "src/satori.blood"
        prior = source.read_bytes()
        source.write_bytes(prior + b"\n")
        self.assertEqual(self.status(3)["status"], "stale")
        self.pin()
        self.start(2)
        source.write_bytes(prior)
        self.assertEqual(self.status(0), result)
        binary.write_bytes(b"changed")
        self.assertEqual(self.status(3)["status"], "stale")
        self.assertEqual((self.run_dir / "work-result.json").read_bytes(), saved)
        (self.run_dir / "work-result.json").write_text("{}")
        self.status(2)

    def test_claim_without_result_cannot_replay(self):
        claim = dict(brief=self.brief, started=int(time.time()),
                     compiler="0"*64, linker=self.env["BLOOD_CC"])
        (self.run_dir / "work-claim.json").write_text(json.dumps(claim))
        self.start(2)
        state = self.status(3)
        self.assertEqual((state["status"], state["remaining"]), ("reconcile", 0))
        self.assertIsNone(state["result"])
        self.assertFalse((self.run_dir / "build").exists())

    def test_refusal_before_reservation(self):
        for delta in (dict(expires_unix=0), dict(attempts=2), dict(check="other"),
                      dict(command="anything"), dict(revision="0"*64)):
            with self.subTest(delta=delta):
                self.file.write_text(json.dumps(dict(self.brief, **delta)))
                self.start(2)
                self.assertFalse(list(self.run_dir.iterdir()))
        self.pin()
        self.run_dir.chmod(0o755)
        self.start(2)
        self.run_dir.chmod(0o700)
        self.env["BLOOD_CC"] = "missing"
        self.start(2)
        self.assertFalse(list(self.run_dir.iterdir()))
        (self.run_dir / "cancelled").touch()
        self.start(2)
        self.assertFalse((self.run_dir / "work-claim.json").exists())


if __name__ == "__main__":
    unittest.main()
