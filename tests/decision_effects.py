"""Narrow wording checks, not a proof of behavior or comprehension."""
from pathlib import Path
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

    def test_hosted_copy(self):
        # No live credentials or recorded jobs enter verification. Inspect
        # the direct branch; indirect or unfamiliar wording needs review.
        source = Path("src/terminal.blood").read_text()
        detail = source.split("fn menu_detail(", 1)[1].split("\nfn ", 1)[0]
        common, guard, rest = detail.partition('if view.launch == "contained_codex" {')
        self.assertTrue(guard, "no direct hosted explanation")
        hosted = rest.partition("} else {")[0].lower()
        self.assertIn("local feedback", hosted)
        self.assertIn("no worker", hosted)
        self.assertNotIn("scope comparison may run", common.lower() + hosted,
                         "hosted reviews cannot run a scope comparison")


if __name__ == "__main__":
    unittest.main()
