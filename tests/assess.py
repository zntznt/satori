"""Black-box tests. Only the Blood executable reads and evaluates packets."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Assess(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = shutil.copytree(ROOT / "examples/export", Path(temp.name) / "work")
        self.file = self.root / "packet.json"
        self.data = json.loads(self.file.read_text())
        self.p = self.data["packet"]
        self.reports = self.p["evidence"]
        self.schema, self.diff = self.reports

    def invoke(self, *args, code=0):
        proc = subprocess.run([ROOT / "satori", "assess", *args], cwd=self.root,
                              capture_output=True, text=True, timeout=4)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        return proc.stdout

    def read(self, code=0):
        self.file.write_text(json.dumps(self.data))
        result = json.loads(self.invoke("--json", code=code))
        if code:
            self.assertTrue(result["error"])
        return result

    def ready(self):
        self.diff["snapshot"] = deepcopy(self.schema["snapshot"])
        result = self.read()
        self.assertEqual(result["status"], "review")
        self.data["decision"] = dict(actor="maintainer", packet=result["packet"], choice="accept")
        self.assertEqual(self.read()["status"], "close")
        return result["packet"]

    def test_example_and_read_only(self):
        def files():
            return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir()}
        before = files()
        text = self.invoke()
        self.assertIn("comparison (csv-diff): missing", text)
        self.assertIn("wrong candidate revision", text)
        raw = self.invoke("--json")
        self.assertEqual(raw, self.invoke("--json"))
        self.assertEqual(before, files())
        result = json.loads(raw)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["findings"][0]["counted"], ["schema-run"])
        for role, path in self.p["manifest"].items():
            expected = sha256((self.root / path).read_bytes()).hexdigest()
            self.assertEqual(result["snapshot"]["files"][role], expected)
            if role == "candidate":
                self.assertIn(f"Candidate: {expected}", text.splitlines())

    def test_owner(self):
        key = self.ready()
        d = self.data["decision"]
        d["choice"] = "reject"
        self.assertEqual(self.read()["status"], "rejected")
        d["actor"] = "worker"
        self.assertEqual(self.read()["status"], "review")
        d["actor"] = "maintainer"
        self.diff["id"] = "new-report"
        changed = self.read()
        self.assertNotEqual(changed["packet"], key)
        self.assertEqual(changed["status"], "review")
        self.assertIn("decision: stale packet", changed["excluded"])

    def test_modified_inputs(self):
        key = self.ready()
        for role, name in self.p["manifest"].items():
            with self.subTest(role=role):
                path = self.root / name
                old = path.read_bytes()
                path.write_bytes(old + b"\0")
                r = self.read()
                self.assertNotEqual(key, r["packet"])
                self.assertEqual(r["status"], "incomplete")
                self.assertIn(role, r["excluded"][0])
                self.assertIn("decision: stale packet", r["excluded"])
                path.write_bytes(old)
        self.p["agreement"]["terms"] = "v2"
        self.assertIn("schema-run: different agreement", self.read()["excluded"])

    def test_precedence(self):
        self.ready()
        self.schema["verdict"] = "fail"
        self.assertEqual(self.read()["status"], "failed")
        self.reports.append(dict(self.schema, id="alternative", verdict="pass"))
        self.assertEqual(self.read()["status"], "conflict")
        self.p["pending"] = True
        self.assertEqual(self.read()["status"], "reconcile")

    def test_exclusions(self):
        self.schema["current"] = False
        self.diff["snapshot"] = self.schema["snapshot"]
        self.diff["source"] = "other"
        self.assertEqual(self.read()["excluded"], [
            "schema-run: stale observation", "previous-run: wrong source"])

    def test_independence(self):
        self.p["agreement"]["criteria"][1]["independent"] = True
        snapshot = self.read()["snapshot"]
        self.schema["snapshot"] = self.diff["snapshot"] = snapshot
        self.reports.append(dict(self.diff, id="copy"))
        self.assertEqual(self.read()["status"], "incomplete")
        self.reports[-1]["origins"] = ["second-test"]
        self.assertEqual(self.read()["status"], "review")

    def test_boundary(self):
        for path in ("../escape", "/outside", "dir/file", ".", "packet.json", "fixture.json", "missing"):
            self.p["manifest"]["candidate"] = path
            self.read(2)
        for name in ("candidate.csv", "packet.json"):
            path = self.root / name
            outside = self.root.parent / name
            path.rename(outside)
            path.symlink_to(outside)
            self.assertIn("error", json.loads(self.invoke("--json", code=2)))
            path.unlink()
            outside.rename(path)

    def test_invalid(self):
        raw = self.file.read_text()
        for bad in ("{", "{}", raw.replace('"pending":', '"pending":true,"pending":'),
                    raw.replace('"pending":', '"unknown":true,"pending":')):
            self.file.write_text(bad)
            self.assertIn("error", json.loads(self.invoke("--json", code=2)))
        for obj, key, value in [(self.p, "version", "2"), (self.schema, "id", self.diff["id"]),
                                (self.schema, "verdict", "maybe"), (self.schema, "source", ""),
                                (self.p["agreement"]["criteria"][0], "id", "comparison"),
                                (self.schema["snapshot"], "agreement", "123")]:
            old = obj[key]
            obj[key] = value
            self.read(2)
            obj[key] = old
        del self.schema["current"]
        self.read(2)


if __name__ == "__main__":
    unittest.main()
