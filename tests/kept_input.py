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

    def test_not_kept(self):
        self.assertNotIn("[I] Use kept", self.p.drive("1\ni\nq\n"))
        self.assertFalse((self.p.saved / "child").exists())


if __name__ == "__main__":
    unittest.main()
