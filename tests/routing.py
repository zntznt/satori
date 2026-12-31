"""Routing decisions with disposable local peers; no real providers."""
import json
import subprocess
import unittest

import live_turn


class Routing(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        p.drive(p.create + "q\n")
        self.path = p.saved / ".routing.json"
        self.probe = p.tmp / "scripts/codex-capacity"
        self.probe.write_text("""#!/bin/sh
echo "$2" > "$HOME/profile-used"
echo '{"fleet":"pass","quota":"pass","memory":"pass","job_storage":"pass","pressure":"pass"}'
""")
        self.rule = dict(provider="codex", model=p.model, capabilities=["edit"], jobs=["label"])
        self.policy = dict(version="workspace-routing-v1", stop_at_percent=68,
                           routes=[dict(self.rule, provider="deepseek"), self.rule])
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.policy))

    def route(self, code=0):
        p = self.p
        result = subprocess.run([p.release, "work", "route", p.store, "label", "--json"],
                                env=p.env, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stdout)
        return json.loads(result.stdout)

    def test_priority_and_budget(self):
        p = self.p
        selection = self.route()
        self.assertEqual(selection["provider"], "codex")
        self.assertIn("paid routes disabled", selection["reasons"][0])
        self.assertFalse(selection["authorized"] or selection["paid_enabled"])
        self.assertEqual(json.loads((p.tmp / "profile-used").read_text())["stop_at_percent"], 68)
        self.assertFalse(p.wire.exists())
        self.assertIn("Select label in All", p.drive(p.submit + "q\n"))

    def test_model_and_capability(self):
        self.policy["routes"] = [dict(self.rule, capabilities=["review"]),
                                 dict(self.rule, jobs=["other"]), dict(self.rule, model="alternative")]
        self.policy["stop_at_percent"] = 99
        self.save()
        self.assertEqual(self.route()["model"], "alternative")
        self.assertEqual(json.loads((self.p.tmp / "profile-used").read_text())["stop_at_percent"], 82)
        self.assertFalse(self.p.wire.exists())

    def test_invalid_policy(self):
        self.policy["paid"] = True
        self.save()
        self.route(2)
        self.assertIn("Invalid routing policy", self.p.drive(self.p.submit + "q\n"))
        self.assertFalse(self.p.wire.exists())

    def test_no_provider(self):
        self.policy["routes"] = self.policy["routes"][:1]
        self.save()
        self.assertEqual(self.route(3)["provider"], "")
        self.assertIn("HOLD", self.p.drive(self.p.submit + "q\n"))
        self.assertFalse((self.p.job / "coding-consent.json").exists())

    def test_changed_during_confirmation(self):
        self.probe.write_text(self.probe.read_text() + '''echo " " >> "$HOME/owner workspace.jobs/.routing.json"
''')
        self.assertIn("Routing policy changed", self.p.drive(self.p.submit + "q\n"))
        self.assertFalse((self.p.job / "coding-consent.json").exists())

    def test_hold_before_consent(self):
        self.probe.write_text(self.probe.read_text().replace('"quota":"pass"', '"quota":"hold"'))
        self.assertIn("quota held", self.route(3)["reasons"][-1])
        self.assertIn("HOLD", self.p.drive(self.p.submit + "q\n"))
        self.assertFalse(self.p.wire.exists())


if __name__ == "__main__":
    unittest.main()
