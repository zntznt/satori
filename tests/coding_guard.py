"""Disposable Linux runtime rehearsals; no Codex process, API or inference."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess as sp
import time
import unittest

import admission
import connection

CLI = admission.CLI
FLAG = "--attest-no-extra-charges"
TEMPLATE = CLI.parent / "examples/work/resources.json"


class Guard(unittest.TestCase):
    call = admission.Admission.call
    prepare = admission.Admission.prepare
    observe = admission.Admission.observe

    def setUp(self):
        admission.Admission.setUp(self)
        self.workspace = self.tmp / "empty"
        self.workspace.mkdir(mode=0o700)
        self.profile = self.tmp / "profile"
        self.settings = dict(json.loads(TEMPLATE.read_text()), stop_at_percent=82,
                             min_available_mib=1, min_free_mib=1, max_pressure_percent=100)
        self.flags = [FLAG, "--resources", self.profile]
        self.model = self.args[1] = connection.MODEL
        self.tool.chmod(0o700)

    def plan(self, **changes):
        self.profile.write_text(json.dumps(dict(self.settings, **changes)))
        return self.call("coding-plan", *self.args, *self.flags)

    def approve(self):
        plan = self.plan()
        r = self.call("approve-coding", *self.args, plan["digest"], *self.flags)
        self.guard_args = [self.job, r["consent"], self.model, self.tool, self.workspace]
        self.cmd = [CLI.parent / "scripts/check-codex", self.model, self.tool, self.job, r["consent"]]
        return r

    def status(self):
        r = self.call("dispatch-status", self.job, code=3)
        self.assertFalse(r["admitted"] or r["retry"] or r["turn_spent"])
        return r["status"]

    def test_limits(self):
        default = self.call("coding-plan", *self.args, FLAG)
        self.assertEqual(default["effective_resources"], json.loads(TEMPLATE.read_text()))
        plan = self.plan()
        self.assertEqual(plan["terms"]["resources"], self.settings)
        self.assertEqual(plan["terms"]["policy"], default["terms"]["policy"])
        self.assertNotEqual(plan["digest"], default["digest"])
        for field, value in [("stop_at_percent", 0), ("stop_at_percent", 101),
                             ("min_free_mib", -1), ("max_pressure_percent", 0),
                             ("setup_timeout_seconds", 31), ("ignore_fleet", True)]:
            self.profile.write_text(json.dumps(dict(self.settings, **{field: value})))
            self.call("coding-plan", *self.args, *self.flags, code=2)
        self.plan(stop_at_percent=60)
        self.call("approve-coding", *self.args, plan["digest"], *self.flags, code=2)
        data = admission.Admission.snapshot(self)
        self.profile.write_text("{}")
        for percent in (81, 82):
            data["fleet"]["most_restrictive_percent"] = percent
            limits = data["limits"]
            for bucket in (limits["rateLimits"], limits["rateLimitsByLimitId"]["codex"]):
                bucket["primary"]["usedPercent"] = percent
            holds = self.observe(data)
            for hold in ("shared_quota", "provider_limits_or_credits"):
                self.assertEqual(hold in holds, percent == 82)
        self.assertEqual(self.call("guard-preview", *self.guard_args), self.settings)

    def test_competing_and_crash(self):
        self.approve()
        def claim(_):
            return sp.run([CLI, "work", "guard-claim", *self.guard_args, "--json"],
                          timeout=6, capture_output=True)
        with ThreadPoolExecutor(2) as pool:
            runs = list(pool.map(claim, range(2)))
        self.assertEqual(sorted(p.returncode for p in runs), [0, 2])
        key = json.loads(next(p.stdout for p in runs if not p.returncode))["claim"]
        self.assertEqual(self.status(), "interrupted")
        self.call("guard-end", self.job, key, "checked", code=2)
        self.call("guard-claim", *self.guard_args, code=2)
        self.file.write_text("changed")
        self.call("guard-boundary", self.job, key, *self.guard_args[2:], code=2)
        self.assertFalse((self.job / "guard-boundary.json").exists())

    def test_mismatch(self):
        self.approve()
        for index, replacement in [(1, "0"*64), (2, "other"), (3, CLI), (4, self.job)]:
            args = self.guard_args.copy()
            args[index] = replacement
            self.call("guard-claim", *args, code=2)
        self.assertFalse((self.job / "coding-guard.json").exists())

    def peer(self, usage=32, **changes):
        # A native fixture is required because reviewed harnesses are pinned ELF files.
        sp.run(["cc", "-x", "c", "-", "-o", self.tool], check=True, text=True, input=r"""
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
int main(void) {
    char cwd[4096], line[8192];
    if (!getcwd(cwd, sizeof cwd) || chdir(getenv("HOME"))) return 2;
    FILE *f = fopen("responses","r");
    if (!f) return 2;
    if (!access("stall",F_OK)) sleep(8);
    while (fgets(line,sizeof line,f)) {
        for (char *s=line; *s; ++s) {
            if (*s=='@') fputs(cwd,stdout); else putchar(*s);
        }
    }
    fflush(stdout);
    FILE *g=fopen("sent","w");
    if (!g) return 2;
    while (fgets(line,sizeof line,stdin)) fputs(line,g);
    return 0;
}
""")
        self.settings.update(changes)
        self.approve()
        (self.tmp / "responses").write_text(connection.frames(connection.replies("@")))
        fleet = self.tmp / "fleet"
        fleet.write_text("""#!/bin/sh
case "$*" in
  "admit codex") exit 0 ;;
  quota)
    if [ -e "$HOME/second" ]; then USED=93; fi
    if [ -n "$CHANGE" ]; then touch "$HOME/second"; fi
    echo "codex focused only | weekly 20% used, resets later, 5h $USED% used, resets later" ;;
  *) exit 2 ;;
esac
""")
        fleet.chmod(0o700)
        self.env = dict(HOME=str(self.tmp), PATH=f"{self.tmp}:/usr/bin:/bin", USED=str(usage))

    def run_guard(self, code):
        r = sp.run(self.cmd, env=self.env, capture_output=True, timeout=12)
        self.assertEqual(r.returncode, code, r.stderr)
        return r

    def test_checked(self):
        self.peer(usage=81)
        self.run_guard(0)
        sent = [json.loads(line)["method"] for line in (self.tmp / "sent").read_text().splitlines()]
        self.assertEqual(sent, ["initialize", "initialized", "thread/start", "account/read",
                                "account/rateLimits/read", "model/list"])
        self.assertEqual(self.status(), "checked")
        self.run_guard(3)
        self.assertFalse((self.job / "coding-turn.json").exists())

    def test_fleet_and_capacity(self):
        self.peer(usage=82, min_free_mib=1073741824)
        self.run_guard(75)
        self.env["USED"] = "20"
        self.run_guard(75)
        self.assertFalse((self.job / "coding-guard.json").exists())

    def test_late_quota_hold(self):
        self.peer()
        self.env["CHANGE"] = "yes"
        self.run_guard(75)
        self.assertEqual(self.status(), "failed")
        self.assertFalse((self.job / "guard-boundary.json").exists())
        self.run_guard(3)

    def test_threshold(self):
        self.peer(usage=82)
        self.run_guard(75)
        self.assertFalse((self.job / "coding-guard.json").exists())

    def test_timeout(self):
        self.peer(setup_timeout_seconds=1)
        (self.tmp / "stall").touch()
        self.run_guard(3)
        self.assertEqual(self.status(), "timeout")

    def test_cancel(self):
        self.peer()
        (self.tmp / "stall").touch()
        with sp.Popen(self.cmd, env=self.env, stderr=sp.PIPE) as p:
            for _ in range(100):
                if (self.job / "coding-guard.json").exists() or p.poll() is not None:
                    break
                time.sleep(.025)
            self.assertEqual(self.status(), "checking")
            self.call("cancel", self.job, code=3)
            _, err = p.communicate(timeout=6)
            self.assertEqual(p.returncode, 3, err)
        self.assertEqual(self.status(), "cancelled")


if __name__ == "__main__":
    unittest.main()
