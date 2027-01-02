"""Offline pre-claim diagnostics. No provider, service manager or Fleet calls."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from admission import FLEET_SAMPLE, FLEET_STUB

ROOT = Path(__file__).resolve().parents[1]
CONSENT = "a" * 64
PROFILE = (ROOT / "examples/work/resources.json").read_text()


class CapacityDetail(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.scripts = self.root / "scripts"
        self.scripts.mkdir()
        self.note = self.root / "capacity-detail.json"
        self.env = dict(HOME=str(self.root), PATH=f"{self.scripts}:/usr/bin:/bin")
        self.tool("fleet", FLEET_STUB)
        self.tool("free", 'echo "Mem: 10240 ${AVAILABLE:-5120}"')
        self.tool("df", 'echo header; echo "job 0 0 ${FREE_KIB:-2097152}"')
        for name in ("memory", "io"):
            (self.root / f"{name}.pressure").write_text("full avg10=4.99\n")
        self.probe = self.scripts / "codex-capacity"
        self.probe.write_text((ROOT / "scripts/codex-capacity").read_text().replace(
            "/sys/fs/cgroup/", '"$HOME"/'))
        self.probe.chmod(0o700)

    def tool(self, name, body):
        file = self.scripts / name
        file.write_text("#!/bin/sh\n" + body + "\n")
        file.chmod(0o700)

    def probe_once(self, *args, status=75, **env):
        out = subprocess.run([self.probe, self.root, PROFILE, *args],
                             env={**self.env, **env}, capture_output=True, timeout=5)
        self.assertEqual(out.returncode, status, out.stderr)
        return json.loads(out.stdout)

    def test_observation_and_boundary_are_not_preclaim_evidence(self):
        sample = self.probe_once("--observe", AVAILABLE="0")
        self.assertEqual(sample["available_mib"], 0)
        self.assertEqual(sample["consent"], "")
        self.probe_once(CONSENT, "boundary", USED="75")
        boundary = json.loads((self.root / "boundary-capacity.json").read_bytes())
        self.assertEqual(boundary["quota"], "hold")
        self.assertFalse(self.note.exists())

    def test_legacy_and_passing(self):
        checks = dict.fromkeys(["fleet", "memory", "quota", "job_storage", "pressure"], "pass")
        self.assertEqual(self.probe_once(CONSENT, status=0), checks)
        checks["quota"] = "hold"
        self.assertEqual(self.probe_once(USED="75"), checks)
        self.assertFalse(self.note.exists())

    def test_snapshot_worst_window_and_pressure(self):
        (self.root / "io.pressure").write_text("full avg10=7.23\n")
        self.probe_once(CONSENT, USED="75.05", AVAILABLE="5119", FREE_KIB="2097151")
        self.assertEqual(json.loads(self.note.read_text()), dict(
            version="capacity-v1", consent=CONSENT, fleet="pass", quota="hold",
            memory="hold", job_storage="hold", pressure="hold", pressure_bp=723,
            max_pressure_bp=500, used_bp=7505, limit_bp=7500, available_mib=5119,
            min_available_mib=5120, free_mib=2047, min_free_mib=2048))
        self.assertEqual(self.note.stat().st_mode & 0o777, 0o600)
        self.assertFalse(list(self.root.glob(".capacity-detail.*")))

    def test_missing_data_and_no_clobber(self):
        (self.root / "io.pressure").unlink()
        self.probe_once(CONSENT, ADMIT="75", FREE_KIB="bad", AVAILABLE="bad")
        first = self.note.read_bytes()
        report = json.loads(first)
        self.assertEqual(report["fleet"], "hold")
        for key in ("quota", "memory", "job_storage", "pressure"):
            self.assertEqual(report[key], "unknown")
        for key in ("used_bp", "available_mib", "free_mib", "pressure_bp"):
            self.assertEqual(report[key], -1)
        self.probe_once("b"*64, USED="80")
        self.assertEqual(self.note.read_bytes(), first)

    def test_failed_quota_with_valid_output(self):
        self.probe_once(CONSENT, QUOTA_RC="1")
        report = json.loads(self.note.read_text())
        self.assertEqual(report["quota"], "unknown")
        self.assertEqual(report["used_bp"], -1)

    def test_one_read_per_gate(self):
        self.probe_once("--observe", USED="74.99", status=0)
        self.probe_once("--observe", USED="75")
        self.assertEqual((self.root / "fleet-calls").read_text().splitlines(), ["sample"]*2)

    def test_contradictory_or_stale_observations_hold(self):
        for change in ('.version="future"', '.decision="hold"', '.requested="claude"',
                       '.providers={}', '.observed_at-=30', '.observed_at+=20',
                       '.providers.codex.reset_at=1', '.providers.codex.fresh=false',
                       '.providers.codex.used_bp="12"', '.providers.codex.used_bp=3.1',
                       '.providers.codex.used_bp=-1', '.providers.codex.used_bp=10001',
                       '.providers.claude={reason:"quota"}', '.,.'):
            with self.subTest(change=change):
                self.tool("fleet", FLEET_SAMPLE + " | jq -c '" + change + "'")
                report=self.probe_once("--observe")
                self.assertEqual(report["fleet"], "unknown")
                self.assertEqual(report["used_bp"], -1)
        self.tool("fleet", "echo 'codex normal | weekly 1% used, resets later'")
        self.assertEqual(self.probe_once("--observe")["fleet"], "unknown")

    def test_supervisor_preclaim_hold(self):
        supervisor = self.scripts / "check-codex"
        supervisor.write_bytes((ROOT / "scripts/check-codex").read_bytes())
        supervisor.chmod(0o700)
        self.tool("bwrap", "exit 1")
        cli = self.root / "satori"
        cli.write_text('#!/bin/sh\n[ "$2" = live-preview ] || exit 9\ncat <<EOF\n' +
                       PROFILE + '\nEOF\n')
        cli.chmod(0o700)
        (self.root / "coding-consent.json").touch()
        out = subprocess.run([supervisor, "--submit-contained", "fixture", "/usr/bin/false",
                              self.root, CONSENT], env={**self.env, "USED": "75"},
                             capture_output=True, timeout=5)
        self.assertEqual(out.returncode, 76, out.stderr)
        self.assertEqual(json.loads(self.note.read_bytes())["used_bp"], 7500)
        self.assertFalse((self.root / "coding-guard.json").exists())
        self.assertEqual(out.stderr, b"")


if __name__ == "__main__":
    unittest.main()
