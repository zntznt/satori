"""Offline checked-session boundary. Static fixture only, no credentials or provider."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess as sp
import time
import unittest

import admission
import connection

CLI = admission.CLI
ROOT = CLI.parent
DRIVER = Path(os.environ["SATORI_TEST_DRIVER"]).resolve()
BOX = ROOT / "scripts/codex-box"


class Boundary(unittest.TestCase):
    call = admission.Admission.call
    prepare = admission.Admission.prepare

    def setUp(self):
        admission.Admission.setUp(self)
        self.space = self.tmp / "empty"
        self.space.mkdir(mode=0o700)

    def work(self, *args):
        return sp.run([self.cli, "work", *args, "--json"], timeout=10, env={},
                      capture_output=True, check=True).stdout

    def reserve(self, cli):
        self.cli = cli
        args = [self.job, connection.MODEL, self.tool, str(self.expiry)]
        flag = "--attest-no-extra-charges"
        plan = json.loads(self.work("coding-plan", *args, flag))
        self.payload = plan["terms"]["payload"]
        approval = json.loads(self.work("approve-coding", *args, plan["digest"], flag))
        lease = self.path.open()
        self.addCleanup(lease.close)
        fcntl.flock(lease, fcntl.LOCK_EX)
        self.tail = [connection.MODEL, self.tool, self.space]
        claim = json.loads(self.work("guard-claim", self.job, approval["consent"], *self.tail))
        self.key = claim["claim"]
        self.cmd = [cli, "seal-codex", self.job, self.key, *self.tail]

    def exercise(self, cli, mode):
        self.reserve(cli)
        replies = connection.replies("/work")
        if mode == "quota":
            replies[3]["rateLimits"]["primary"]["usedPercent"] = 91
        final = [replies[2], replies[3]]
        wire = connection.frames(connection.replies("/work") + final)
        with sp.Popen(self.cmd, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE, env={}) as p:
            try:
                p.stdin.write(wire.encode())
                p.stdin.flush()
                for _ in range(250):
                    if (self.job / "guard-session.json").exists() or p.poll() is not None:
                        break
                    time.sleep(.02)
                self.assertTrue((self.job / "guard-session.json").exists())
                if mode == "kill":
                    p.kill()
                elif mode == "cancel":
                    self.call("cancel", self.job, code=3)
                else:
                    self.work("guard-boundary", self.job, self.key, *self.tail)
                output, err = p.communicate(timeout=6)
            finally:
                if p.poll() is None:
                    p.kill()
        frames = [json.loads(line) for line in output.splitlines()]
        self.assertNotIn(b"private-account", output+err)
        seal = self.job / "guard-seal.json"
        if mode != "ok":
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse(seal.exists())
            self.assertNotIn("turn/start", [f["method"] for f in frames])
        else:
            self.assertEqual(p.returncode, 0, err)
            self.assertEqual([f["id"] for f in frames if "id" in f],
                             [1, 2, 3, 4, 8, 6, 7] + ([5] if cli == DRIVER else []))
            data = json.loads(seal.read_bytes())
            self.assertEqual(data["claim"], self.key)
            self.assertEqual(data["payload"], self.payload)
            if cli == DRIVER:
                self.assertEqual(frames[-1]["method"], "turn/start")
                self.assertEqual(sha256(output.splitlines()[-1]).hexdigest(), data["request"])
            else:
                self.assertNotIn(b"turn/start", output)
                self.assertNotIn(b"namespace satori", output)
                self.work("guard-end", self.job, self.key, "checked")
        retry = sp.run(self.cmd, input=b"", capture_output=True, timeout=5)
        self.assertNotEqual(retry.returncode, 0)
        self.assertEqual(retry.stdout, b"")

    def test_no_production_send(self):
        self.exercise(CLI, "ok")
        def status():
            return self.call("dispatch-status", self.job, code=3)["status"]
        self.assertEqual(status(), "checked")
        seal = self.job / "guard-seal.json"
        data = json.loads(seal.read_bytes())
        seal.write_text(json.dumps(dict(data, request="0"*64)))
        self.assertEqual(status(), "inspect")
        seal.unlink()
        (self.job / "guard-session.json").unlink()
        self.assertEqual(status(), "inspect")

    def test_one_offline_frame(self):
        self.exercise(DRIVER, "ok")

    def test_quota_changed(self):
        self.exercise(DRIVER, "quota")

    def test_cancel_before_boundary(self):
        self.exercise(DRIVER, "cancel")

    def test_crash_before_boundary(self):
        self.exercise(DRIVER, "kill")

    def test_namespace(self):
        marker = self.tmp / "owner-only"
        marker.write_text("private")
        # Static process verifies the same mounts as the server, minus login,
        # DNS and certificates. No host binaries or library tree needed.
        source = r"""
#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
int main(void) {
    char cwd[128];
    if (!getcwd(cwd,sizeof cwd) || strcmp(cwd,"/work")) return 2;
    if (getenv("OWNER_MARKER") || !access(OWNER,F_OK) || !access(BASE,F_OK) ||
        !access(JOB,F_OK) || !access("/home/runtime/.codex/auth.json",F_OK) ||
        !access("/bin/sh",F_OK)) return 3;
    if (!access(FD,F_OK)) return 5;
    if (!fopen("/tmp/ok","w") || fopen("/work/edit","w")) return 4;
    return 0;
}
"""
        handle = marker.open()
        self.addCleanup(handle.close)
        sp.run(["cc", "-static", "-x", "c", "-", "-o", self.tool,
                "-DOWNER="+json.dumps(str(marker)), "-DBASE="+json.dumps(str(ROOT)),
                "-DJOB="+json.dumps(str(self.job)), "-DFD="+json.dumps("/proc/self/fd/"+str(handle.fileno()))], input=source, text=True, check=True)
        env = dict(os.environ, OWNER_MARKER="not for server")
        with handle as private:
            result = sp.run([BOX, "--offline-test", self.tool], env=env,
                            pass_fds=(private.fileno(),), capture_output=True, timeout=6)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(marker.read_text(), "private")
        refused = sp.run([BOX, "--subscription", self.tool], env=env, capture_output=True)
        self.assertEqual(refused.returncode, 3)


if __name__ == "__main__":
    unittest.main()
