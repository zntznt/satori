"""Private executable copy and synthetic completion only. No curl, network or real key."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import time
import unittest

import live_turn


class DeepSeek(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        (p.base / "other.js").write_text("draft")
        p.drive(p.create + p.create.replace("label", "other") + "q\n")
        self.keys = {i: p.call("checkpoint", p.store, i)["key"] for i in ["label", "other"]}
        self.base = Path(str(p.store) + ".spend")
        self.base.mkdir(mode=0o700)
        self.policy = dict(version="deepseek-flash-usd-v1", total_microusd=321000,
                           reserve_microusd=320000, jobs=["label", "other"], expires=int(time.time()) + 600)
        self.save()
        self.route = p.saved / ".routing.json"
        self.route.write_text(json.dumps(dict(version="workspace-routing-v1", stop_at_percent=70,
            routes=[dict(provider="deepseek", model="deepseek-flash", capabilities=["edit"], jobs=[])])))
        self.helper = p.tmp / "scripts/deepseek-once"
        self.helper.write_text("""#!/usr/bin/python3 -I
import json, sys
body = json.load(open(sys.argv[1]))
assert body['model'] == 'deepseek-flash' and not body['stream']
assert body['thinking']['type'] == 'disabled' and body['max_tokens'] == 4096
task = json.loads(body['messages'][1]['content'])
edit = dict(id=task['assignment']['id'], before='draft', after='pending', evidence='offline fixture')
print(json.dumps(dict(id="offline", usage=dict(prompt_tokens=120, completion_tokens=40), model='deepseek-flash', object='chat.completion', choices=[
    dict(index=0, finish_reason='stop', message=dict(role='assistant', content=json.dumps(edit)))])))
""")
        self.helper.chmod(0o700)

    def save(self):
        (self.base / "policy.json").write_text(json.dumps(self.policy))

    def cmd(self, op, args, answer, key=True):
        p = self.p
        env = dict(p.env)
        if key:
            env["SATORI_DEEPSEEK_API_KEY"] = "offline-test-only"
        return subprocess.run([p.release, "work", op, p.store, *args],
                              input=(answer+"\n").encode(), capture_output=True, timeout=15, env=env)

    def send(self, name="label", **kw):
        return self.cmd("deepseek", [name, self.keys[name]], f"pay {name} 320000", **kw)

    def budget(self):
        return self.p.call("budget", self.p.store)

    def test_reserve_and_settle(self):
        p = self.p
        r = self.send()
        self.assertEqual(r.returncode, 0, r.stdout[-400:])
        self.assertIn("DeepSeek Flash", p.drive("1\nq\n"))
        self.assertNotEqual(self.send().returncode, 0)
        self.assertNotEqual(self.send("other").returncode, 0)
        self.assertNotIn("LIVE REVIEW", p.drive(p.submit + "q\n"))
        held = self.budget()
        self.assertEqual(held["held_microusd"], 320000)
        token = held["entries"][0]["reservation"]
        args = ["label", token, "750"]
        self.assertEqual(self.cmd("reconcile", args, "reconcile label 750").returncode, 0)
        self.assertNotEqual(self.cmd("reconcile", args, "reconcile label 750").returncode, 0)
        self.assertEqual(self.budget()["charged_microusd"], 750)
        self.assertEqual(self.send("other").returncode, 0)
        self.assertEqual(self.budget()["held_microusd"], 320000)
        for f in self.base.rglob('*.json'):
            self.assertNotIn("offline-test-only", f.read_text())

    def test_transport_and_missing_hold(self):
        # Replace the absolute curl executable in a private copy, never via PATH.
        mock = self.p.tmp / "curl-stub"
        mock.write_text("""#!/usr/bin/python3 -I
import os, sys
assert sys.stdin.read().strip() == 'Authorization: Bearer offline-test-only'
assert 'SATORI_DEEPSEEK_API_KEY' not in os.environ
assert 'offline-test-only' not in str(sys.argv)
assert sys.argv[1] == '--disable' and '--retry' not in sys.argv
assert sys.argv[-1] == 'https://api.deepseek.com/chat/completions'
sys.argv = [sys.argv[0], sys.argv[sys.argv.index('--data-binary') + 1][1:]]
""" + self.helper.read_text())
        mock.chmod(0o700)
        script = (Path(__file__).resolve().parents[1] / "scripts/deepseek-once").read_text()
        self.assertEqual(script.count("/usr/bin/curl"), 1)
        self.helper.write_text(script.replace('/usr/bin/curl', '"'+str(mock)+'"'))
        r = self.send()
        self.assertEqual(r.returncode, 0, r.stdout[-400:])
        usage = json.loads((self.base / "label/usage.json").read_text())
        self.assertEqual(usage["prompt_tokens"], 120)
        (self.base / "label/hold.json").unlink()
        self.assertNotEqual(self.send("other").returncode, 0)
        self.assertFalse((self.base / "other").exists())

    def test_overlapping_reservations(self):
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(self.send, ["label", "other"]))
        self.assertEqual(sum(r.returncode == 0 for r in results), 1)
        self.assertEqual(len(self.budget()["entries"]), 1)

    def test_unknown_charge_is_not_released(self):
        self.helper.write_text("#!/bin/sh\nexit 1\n")
        self.assertEqual(self.send().returncode, 3)
        self.assertEqual(self.budget()["held_microusd"], 320000)
        self.assertNotEqual(self.send().returncode, 0)
        self.assertNotEqual(self.send("other").returncode, 0)
        self.assertFalse((self.p.job / "inbox/proposal.json").exists())

    def test_no_opt_in_or_credentials(self):
        self.assertNotEqual(self.send(key=False).returncode, 0)
        self.assertNotEqual(self.cmd("deepseek", ["label", self.keys["label"]], "yes").returncode, 0)
        for patch in [dict(expires=1), dict(jobs=[]), dict(reserve_microusd=1), dict(total_microusd=0)]:
            (self.base / "policy.json").write_text(json.dumps(dict(self.policy, **patch)))
            self.assertNotEqual(self.send().returncode, 0)
        self.save()
        self.route.unlink()
        self.assertNotEqual(self.send().returncode, 0)
        self.assertFalse(self.budget()["entries"])
        self.assertFalse((self.p.job / "api-turn.json").exists())


if __name__ == "__main__":
    unittest.main()
