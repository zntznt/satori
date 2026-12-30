"""Queue acceptance and crash handling. Real Blood CLI; disposable runner."""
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
  ./satori work verification-plan "$2" "$3" examples/verification/terminal.json --json |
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

    def test_queue_cancel(self):
        self.command("queue", "label", "yes\n", 2)
        self.assertIn("No queued", self.command("watch", "0"))
        pin = self.queue()
        self.assertIn("queued", self.command("status", pin))
        self.command("queue", "label", code=2)
        self.command("cancel", pin)
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertFalse((self.root / "launches").exists())

    def test_claim_is_single_use(self):
        pin = self.queue()
        self.command("watch", "0", code=2)
        self.assertIn("claimed_check_evidence", self.command("status", pin))
        self.assertIn("No queued", self.command("watch", "0"))
        self.assertEqual((self.root / "launches").read_text(), "queued\n")

    def test_intervening_note(self):
        self.queue()
        self.peer.drive("1\n3\nChanged context\nyes\nq\n")
        self.command("watch", "0", code=2)
        self.assertFalse((self.root / "launches").exists())

    def test_deferred(self):
        self.peer.drive("1\n4\nyes\nq\n")
        self.command("queue", "label", code=2)
        self.assertFalse((self.root / "launches").exists())


if __name__ == "__main__":
    unittest.main()
