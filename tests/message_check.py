"""Checked dispatch, with a disposable Codex peer and no execution of drafts."""
import json
import shutil
import unittest
import live_turn

ROOT = live_turn.CLI.parent


class MessageCheck(unittest.TestCase):
    def setUp(self):
        p = self.peer = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        p.release = p.base / "satori"
        shutil.copy(ROOT / "satori", p.release)
        recipe = "examples/verification/terminal.json"
        for name in [recipe] + json.loads((ROOT / recipe).read_bytes())["files"]:
            f = p.base / name
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, f)
        shutil.copy(ROOT / "scripts/auto-verify", p.base / "scripts")
        shutil.copy(p.tmp / "scripts/codex-capacity", p.base / "scripts")
        (p.tmp / ".cache").mkdir(exist_ok=True)
        heavy = p.tmp / ".local/bin/heavy"
        heavy.write_text('#!/bin/bash\necho called >> launches\nexit 75\n')
        heavy.chmod(0o700)
        mock = p.base / "scripts/verify-terminal"
        mock.write_text("""#!/bin/bash
if [[ $1 == profile ]]; then printf '%064d\\n' 1; exit; fi
./satori work verification-plan "$2" "$3" examples/verification/terminal.json --json |
    jq '{plan:.digest,tools:(("0"*63)+"1"),grant_digest:("a"*64)}'
""")
        mock.chmod(0o700)
        source = (p.base / "src/terminal.blood").read_text()
        self.label = "No matches. Choose A for all situations."
        self.line = source[:source.index(self.label)].count("\n")+1
        self.begin = (p.create.replace("label.js", "src/terminal.blood") +
                      "j\nlabel\nv\n" + "\n"*((len(source.encode())-1)//2048))
        self.prefix = self.begin + str(self.line) + "\n15\n"

    def submit(self, replacement, end="allow label\nsend label\nq\n"):
        p = self.peer
        p.fake_peer("ok", before=self.label, after=replacement)
        shutil.copy(p.tmp / "scripts/codex-box", p.base / "scripts")
        return p.drive(self.prefix + end)

    def test_one_use(self):
        p = self.peer
        out = self.submit("Nothing matches. Press A to see everything.")
        self.assertIn("Matched the one-use message permission", out[-2500:])
        self.assertIn("Verification label | unconfirmed", out)
        wire = p.wire.read_bytes()
        self.assertIn("Reservation spent", p.drive("1\nq\n"))
        self.assertEqual(wire, p.wire.read_bytes())
        self.assertEqual((p.base / "launches").read_text(), "called\n")
        self.assertEqual(p.call("history", p.store, "label"), [])

    def test_interpolation_is_not_plain_text(self):
        out = self.submit("No matches. $filter")
        self.assertIn("Registered label.", out)
        self.assertIn("Draft outside the allowed message", out)
        self.assertFalse((self.peer.base / "launches").exists())
        self.assertFalse((self.peer.saved / "label/return-check.json").exists())

    def test_wrong_line(self):
        source = (self.peer.base / "src/terminal.blood").read_text()
        self.prefix = self.begin + str(source[:source.index("End of change.")].count("\n")+1) + "\n15\n"
        out = self.submit("No results.")
        self.assertIn("Draft outside the allowed message", out)
        self.assertFalse((self.peer.base / "launches").exists())

    def test_allow_does_not_send(self):
        out = self.submit("No results.", "allow label\nyes\nq\n")
        self.assertIn("Cancelled. No approval.", out)
        self.assertFalse(self.peer.wire.exists())
        self.assertFalse((self.peer.base / "launches").exists())


if __name__ == "__main__":
    unittest.main()
