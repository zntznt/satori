"""Narrow wording checks, not a proof of behavior or comprehension."""
import json
import unittest


class DecisionEffects(unittest.TestCase):
    def test_manual_preview(self):
        import terminal
        owner = terminal.Terminal()
        self.addCleanup(owner.doCleanups)
        owner.setUp()
        owner.response.replace(owner.drop)
        owner.collect()
        screen = owner.session(f"+\ndraft\n{owner.job}\nyes\nn\n1\nq\n").lower()
        self.assertIn("preference", screen)
        self.assertIn("armed revision", screen)
        self.assertNotIn("local feedback only", screen)

    def test_hosted_copy(self):
        # Exercise the release, including the normal registration path.
        # The disposable fixture supplies a fake peer and synthetic account.
        import live_turn
        owner = live_turn.Live()
        self.addCleanup(owner.doCleanups)
        owner.setUp()
        owner.wizard()
        created = owner.drive(owner.create + owner.submit + "q\n")
        self.assertIn("Registered label.", created)
        sent = owner.wire.read_bytes()
        screen = owner.drive("1\nq\n").lower()
        self.assertIn("needs_review", screen)
        self.assertIn("preference", screen)
        self.assertIn("local feedback", screen)
        self.assertIn("no worker", screen)
        self.assertNotIn("armed revision", screen)
        self.assertNotIn("scope comparison", screen)
        self.assertNotIn("scope check", screen)
        self.assertEqual(owner.wire.read_bytes(), sent)
        self.assertEqual(owner.call("history", owner.store, "label"), [])
        self.assertEqual(sum(json.loads(line)["method"] == "turn/start"
                             for line in sent.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
