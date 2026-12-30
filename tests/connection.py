"""Offline only. A fake stdio peer and guard exercise the release CLI and launcher."""
import json
import os
from pathlib import Path
import signal
import subprocess as sp
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODEL = "fixture-model"


def replies(cwd):
    window = dict(usedPercent=21, windowDurationMins=300, resetsAt=int(time.time())+600)
    bucket = dict(limitId="codex", planType="plus", primary=window, secondary=None,
                  credits=dict(hasCredits=False, unlimited=False), spendControlReached=False)
    return [dict(userAgent="fixture"),
            dict(thread=dict(id="private-thread", cwd=cwd, modelProvider="openai",
                             ephemeral=True, turns=[]), model=MODEL, modelProvider="openai",
                 approvalPolicy="never", sandbox=dict(type="readOnly", networkAccess=False),
                 isolatedDynamicTools=True, cwd=cwd, instructionSources=[], serviceTier=None),
            dict(account=dict(type="chatgpt", planType="plus", email="private-account")),
            dict(rateLimits=bucket, rateLimitsByLimitId=dict(codex=bucket), ordinaryUsageAllowed=True),
            dict(data=[dict(model=MODEL, hidden=False)])]


def frames(values):
    return "".join(json.dumps(dict(id=8 if i == 5 else i, result=v))+"\n" for i, v in enumerate(values, 1))


class Connection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.guard = self.base / "fleet"
        self.guard.write_text('#!/bin/sh\ntest "$*" = "admit codex"\n')
        self.guard.chmod(0o700)
        self.peer = self.base / "peer"
        self.env = dict(PATH=f"{self.base}:/usr/bin:/bin", HOME=str(self.base), API_MARKER="private")
        self.cmd = [ROOT / "scripts/check-codex", MODEL, self.peer]

    def test_protocol(self):
        for mode, count in [("ok", 6), ("eof", 1), ("history", 3), ("cwd", 3),
                            ("auth", 4), ("limit", 5), ("hidden", 6), ("other", 6)]:
            with self.subTest(mode=mode):
                data = replies("/empty")
                if mode == "eof":
                    data.clear()
                elif mode == "history":
                    data[1]["thread"]["turns"] = [{}]
                elif mode == "cwd":
                    data[1]["thread"]["cwd"] = "/other"
                elif mode == "auth":
                    data[2]["account"]["type"] = "apiKey"
                elif mode == "limit":
                    data[3]["ordinaryUsageAllowed"] = False
                elif mode == "hidden":
                    data[4]["data"][0]["hidden"] = True
                elif mode == "other":
                    data[4]["data"][0]["model"] = "other-model"
                run = sp.run([ROOT / "satori", "check-codex", MODEL, "/empty"],
                             input=frames(data), capture_output=True, text=True, timeout=4)
                self.assertEqual(run.returncode, 0 if mode == "ok" else 3, run.stderr)
                sent = [json.loads(line) for line in run.stdout.splitlines()]
                self.assertEqual([f["method"] for f in sent], ["initialize", "initialized",
                    "thread/start", "account/read", "account/rateLimits/read", "model/list"][:count])
                self.assertNotIn("private-", run.stderr + run.stdout)
                if mode == "ok":
                    self.assertIn("21%", run.stderr)
                    self.assertFalse(sent[2]["params"]["allowProviderModelFallback"])
                    self.assertEqual(sent[2]["params"]["dynamicTools"], [])

    def launcher(self, body):
        self.peer.write_text("""#!/bin/sh
set -eu
test "$*" = "app-server --forced-login-method chatgpt --listen stdio://"
test -z "${API_MARKER:-}"
test -z "$(ls -A)"
echo "$PWD" > "$HOME/workspace"
echo $$ > "$HOME/pid"
""" + body)
        self.peer.chmod(0o700)

    def test_launcher(self):
        self.launcher("sed \"s|WORKSPACE|$PWD|g\" <<'EOF'\n" + frames(replies("WORKSPACE"))
                      + 'EOF\ncat > "$HOME/sent"\n')
        run = sp.run(self.cmd, capture_output=True, env=self.env, timeout=6)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(run.stdout)
        self.assertNotIn("turn/start", (self.base / "sent").read_text())
        self.closed()

    def closed(self):
        self.assertFalse(Path((self.base / "workspace").read_text().strip()).exists())
        self.assertFalse(Path("/proc", (self.base / "pid").read_text().strip()).exists())

    def test_fleet_hold(self):
        self.guard.write_text("#!/bin/sh\nexit 75\n")
        self.launcher("exit 1\n")
        run = sp.run(self.cmd, env=self.env, capture_output=True, timeout=5)
        self.assertEqual(run.returncode, 75)
        self.assertFalse((self.base / "pid").exists())

    def test_disconnect(self):
        self.launcher('read -r init; echo private-diagnostic >&2; exit 1\n')
        run = sp.run(self.cmd, env=self.env, capture_output=True, timeout=6)
        self.assertEqual(run.returncode, 3)
        self.assertNotIn(b"private-diagnostic", run.stderr)
        self.closed()

    def test_cancel(self):
        self.launcher("exec sleep 20\n")
        with sp.Popen(self.cmd, env=self.env, stdout=sp.PIPE, stderr=sp.PIPE) as p:
            for _ in range(100):
                if (self.base / "pid").exists() or p.poll() is not None:
                    break
                time.sleep(.02)
            p.send_signal(signal.SIGTERM)
            _, err = p.communicate(timeout=6)
            self.assertEqual(p.returncode, 143, err)
        self.closed()


if __name__ == "__main__":
    unittest.main()
