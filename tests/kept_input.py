"""Kept artifact transfer through an offline subscription peer."""
import json
import unittest
from pathlib import Path

import live_turn


class Transfer(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        p.drive(p.create + p.submit + "q\n")
        self.make = "i\nchild\nWrite a guide\nOne paragraph\nMention the status\n60\nyes\n"
        self.send = "j\nchild\nd\nsend child\nq\n"

    def bind(self):
        p = self.p
        out = p.drive("1\n1\nPrivate owner explanation\nyes\n" + self.make + "q\n")
        self.assertIn("Saved child.", out)
        self.job = p.saved / "child/job"
        self.root = Path(json.loads((self.job / "packet.json").read_text())["root"])
        self.assertFalse((self.job / "coding-consent.json").exists())
        p.fake_peer("ok", "child", "The status is pending.", "SATORI_OUTPUT")

    def test_transfer(self):
        self.bind()
        p = self.p
        parent = (p.job / "inbox/proposal.json").read_bytes()
        out = p.drive(self.send)
        self.assertIn("Read-only context from label", out)
        self.assertIn("Select child in All", out)
        text = json.loads(p.wire.read_bytes().splitlines()[-1])["params"]["input"][0]["text"]
        task = json.loads(text)
        self.assertEqual(task["source"], "SATORI_OUTPUT")
        self.assertEqual(task["context"]["text"], json.loads(parent)["replacement"])
        self.assertNotIn("Private owner explanation", text)
        self.assertNotIn(str(p.tmp), text)
        self.assertEqual(parent, (p.job / "inbox/proposal.json").read_bytes())
        self.assertIn("Input: kept label", p.drive("1\nq\n"))

    def test_changed_source(self):
        self.bind()
        self.p.file.write_text("changed")
        self.assertIn("Kept input changed", self.p.drive(self.send))
        self.assertFalse((self.job / "coding-consent.json").exists())

    def test_changed_binding(self):
        self.bind()
        (self.root / "input.json").write_text("{}")
        self.assertIn("Kept input changed", self.p.drive(self.send))
        self.assertFalse((self.job / "coding-consent.json").exists())

    def schedule(self, *jobs):
        folder = Path(str(self.p.store) + ".schedules")
        folder.mkdir(mode=0o700, exist_ok=True)
        spec = dict(version="work-schedule-v1", jobs=[
            dict(id=name, after=deps, gate="keep") for name, deps in jobs])
        (folder / "chain.json").write_text(json.dumps(spec))
        return self.p.call("schedule", self.p.store, "chain")["rows"]

    def test_scheduled_join(self):
        self.bind()
        p = self.p
        self.assertIn("Select child in All", p.drive(self.send))
        make = self.make.replace("child", "summary label")
        out = p.drive("1\n1\nAnother private reason\nyes\n" + make + "q\n")
        self.assertIn("Saved summary.", out)
        parents = [("label", []), ("child", ["label"])]
        bad = self.schedule(*parents, ("summary", ["child"]))
        self.assertEqual(bad[-1]["status"], "blocked")
        self.assertIn("missing direct keep dependency: label", bad[-1]["reason"])
        rows = self.schedule(*parents, ("summary", ["label", "child"]))
        self.assertEqual(rows[-1]["status"], "ready")
        p.fake_peer("ok", "summary", "Combined findings", "SATORI_OUTPUT")
        out = p.drive("w\n@chain\nstop\n10\nallow summary\nstart 1\nq\n")
        self.assertIn("Registered summary.", out)
        text = json.loads(p.wire.read_bytes().splitlines()[-1])["params"]["input"][0]["text"]
        refs = json.loads(text)["references"]
        self.assertEqual([r["text"] for r in refs], [
            json.loads((job / "inbox/proposal.json").read_bytes())["replacement"]
            for job in (self.job, p.job)])
        self.assertNotIn("private reason", text)
        self.assertNotIn("Private owner", text)

    def test_siblings_and_stale_parent(self):
        self.bind()
        p = self.p
        self.assertIn("Saved sibling.", p.drive("1\n" + self.make.replace("child", "sibling") + "q\n"))
        jobs = [("label", []), ("child", ["label"]), ("sibling", ["label"])]
        self.assertEqual([r["status"] for r in self.schedule(*jobs)], ["satisfied", "ready", "ready"])
        out = p.drive("w\n@chain\ncontinue\n10\nallow child\nallow sibling\ncancel\nq\n")
        self.assertIn("Optional: fanout 2", out)
        self.assertFalse((self.job / "coding-consent.json").exists())
        p.file.write_text("changed")
        self.assertEqual([r["status"] for r in self.schedule(*jobs)], ["blocked"] * 3)

    def test_not_kept(self):
        self.assertNotIn("[I] Use kept", self.p.drive("1\ni\nq\n"))
        self.assertFalse((self.p.saved / "child").exists())


if __name__ == "__main__":
    unittest.main()
