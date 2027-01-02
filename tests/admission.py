"""Local-only coding consent and diagnostic admission. No provider or launch."""
from copy import deepcopy
from hashlib import sha256
import json
import os
import shutil
import subprocess as sp
import time
import unittest

import dispatch

CLI = dispatch.CLI

# Synthetic single-snapshot CLI shared by the Linux probes.
FLEET_SAMPLE = """#!/bin/sh
[ "$*" = "admit codex --json" ] || exit 2
echo sample >> "$HOME/fleet-calls"
if [ -e "$HOME/second" ]; then USED=93; fi
if [ -n "$CHANGE" ]; then touch "$HOME/second"; fi
jq -cn --argjson pct "${USED:-24.73}" '
    {version:"fleet-admission-v1", requested:"codex", observed_at:(now|floor),
     decision:"pass",providers:{codex:{fresh:true,reason:"ok",window:"weekly",
     used_bp:($pct*100|round),reset_at:((now|floor)+600)}}}'"""
FLEET_STUB = FLEET_SAMPLE + '\nexit "${ADMIT:-${QUOTA_RC:-0}}"\n'


class Admission(unittest.TestCase):
    call = dispatch.Dispatch.call
    prepare = dispatch.Dispatch.prepare

    def setUp(self):
        dispatch.Dispatch.setUp(self)
        self.prepare("native")
        self.model = "test-model"
        self.tool = self.tmp / "mock harness"
        shutil.copyfile(CLI, self.tool)
        self.tool.chmod(0o700)
        self.expiry = int(time.time()) + 300
        self.args = [self.job, self.model, self.tool, str(self.expiry)]
        self.path = self.job / "coding-consent.json"
        self.evidence = self.tmp / "observations.json"

    def plan(self):
        return self.call("coding-plan", *self.args)

    def approve(self):
        key = self.plan()["digest"]
        return self.call("approve-coding", *self.args, key)

    def observe(self, data):
        self.evidence.write_text(json.dumps(data))
        return self.call("admission", self.job, self.evidence, code=3)["holds"]

    def snapshot(self):
        permit = self.approve()
        now = int(time.time())
        bucket = dict(limitId="codex", planType="plus",
                      primary=dict(usedPercent=20, windowDurationMins=300, resetsAt=now+1200),
                      secondary=dict(usedPercent=40, windowDurationMins=10080, resetsAt=now+2400),
                      credits=dict(hasCredits=False, unlimited=False), spendControlReached=False)
        return dict(consent=permit["consent"], observed_at=now,
                    account=dict(type="chatgpt", planType="plus"),
                    automatic_reload_off=True, paid_fallback_off=True,
                    limits=dict(ordinaryUsageAllowed=True, rateLimits=bucket,
                                rateLimitsByLimitId=dict(codex=deepcopy(bucket))),
                    fleet=dict(provider="codex", most_restrictive_percent=40, current=True,
                               allowed=True, capacity_available=True), workspace="/offline",
                    session=dict(modelProvider="openai", model=self.model, approvalPolicy="never",
                                 thread=dict(id="synthetic-thread", ephemeral=True, turns=[]), isolatedDynamicTools=True,
                                 cwd="/offline", instructionSources=[], serviceTier=None,
                                 sandbox=dict(type="readOnly", networkAccess=False)),
                    owner_store_inaccessible=True, fallback_disabled=True,
                    termination_bounded=True, settlement_ready=True, prior_work_resolved=True)

    def test_included_only_requires_distinct_consent(self):
        strict = self.plan()
        flag = "--included-only"
        opt = self.call("coding-plan", *self.args, flag)
        self.assertEqual(strict["terms"]["policy"], "coding-v1-offline")
        self.assertEqual(opt["terms"]["policy"], "coding-v2-included-only-offline")
        self.assertNotEqual(strict["digest"], opt["digest"])
        self.call("approve-coding", *self.args, strict["digest"], flag, code=2)
        self.call("approve-coding", *self.args, opt["digest"], code=2)
        self.call("coding-plan", *self.args, "--unknown", code=2)
        self.assertFalse(self.path.exists())
        grant = self.call("approve-coding", *self.args, opt["digest"], flag)
        self.approve = lambda: grant
        data = self.snapshot()
        data["settlement_ready"] = False
        self.assertIn("included_only_not_enforced", self.observe(data))
        data["included_only"] = dict(source="offline-control-v2", route=opt["terms"]["route"],
                                     immutable=True, locked_until=self.expiry,
                                     credits_disabled=True, overages_disabled=True,
                                     alternate_billing_disabled=True)
        self.assertEqual(self.observe(data), ["live_admission_not_connected"])
        for prop in data["included_only"]:
            case = deepcopy(data)
            del case["included_only"][prop]
            self.assertIn("included_only_not_enforced", self.observe(case), prop)
        data["included_only"]["locked_until"] -= 1
        self.assertIn("included_only_not_enforced", self.observe(data))
        self.assertFalse(self.call("dispatch", self.job, "codex", code=3)["admitted"])
        self.assertFalse((self.job / "coding-launch.json").exists())

    def test_attestation_is_explicit_and_bound(self):
        flag = "--attest-no-extra-charges"
        plan = self.call("coding-plan", *self.args, flag)
        self.assertIn("cannot incur extra charges", plan["attestation"])
        self.assertEqual(plan["terms"]["policy"], "coding-v3-owner-attested-offline")
        self.assertFalse(plan["authorized"])
        for other in ([], ["--included-only"]):
            prior = self.call("coding-plan", *self.args, *other)
            self.assertNotIn("attestation", prior)
            self.call("approve-coding", *self.args, prior["digest"], flag, code=2)
            self.call("approve-coding", *self.args, plan["digest"], *other, code=2)
        self.call("coding-plan", *self.args, flag, "--included-only", code=2)
        self.assertFalse(self.path.exists())
        permit = self.call("approve-coding", *self.args, plan["digest"], flag)
        self.assertFalse(permit["admitted"])
        self.assertEqual(json.loads(self.path.read_bytes())["terms"], plan["terms"])
        self.approve = lambda: permit
        data = self.snapshot()
        del data["settlement_ready"]
        self.assertEqual(self.observe(data), ["live_admission_not_connected"])
        for field, value, hold in [
            ("automatic_reload_off", False, "billing_unconfirmed"),
            ("paid_fallback_off", False, "billing_unconfirmed"),
            ("included_only", {"credits_disabled": False}, "owner_attestation_conflict"),
            ("owner_store_inaccessible", False, "session_isolation_or_model"),
            ("prior_work_resolved", False, "settlement_or_unresolved_work"),
            ("termination_bounded", False, "termination_unconfirmed"),
            ("account", {"type": "apiKey"}, "subscription_route"),
            ("fleet", dict(data["fleet"], current=False), "shared_quota"),
            ("fleet", dict(data["fleet"], most_restrictive_percent=75), "shared_quota"),
            ("observed_at", 0, "stale_or_unbound_observation"),
        ]:
            with self.subTest(field=field):
                self.assertIn(hold, self.observe({**data, field: value}))
        for attr, value, hold in [("balance", "1", "owner_attestation_conflict"),
                                  ("hasCredits", True, "provider_limits_or_credits")]:
            limits = deepcopy(data["limits"])
            for bucket in (limits["rateLimits"], limits["rateLimitsByLimitId"]["codex"]):
                bucket["credits"][attr] = value
            self.assertIn(hold, self.observe(dict(data, limits=limits)))
        self.assertFalse(self.call("dispatch", self.job, "codex", code=3)["admitted"])
        self.assertFalse((self.job / "coding-launch.json").exists())

    def test_strict_still_requires_settlement(self):
        data = self.snapshot()
        data["settlement_ready"] = False
        self.assertIn("settlement_or_unresolved_work", self.observe(data))

    def test_bindings(self):
        plan = self.plan()
        preview = self.call("adapter-preview", self.job, "codex")
        t = plan["terms"]
        self.assertEqual(t["payload"], preview["payload_digest"])
        self.assertEqual(t["packet"], preview["packet"])
        self.assertEqual(t["source"], preview["source_digest"])
        self.assertEqual(t["harness_digest"], sha256(self.tool.read_bytes()).hexdigest())
        self.assertEqual(t["turns"], 1)
        self.assertFalse(self.path.exists())
        self.assertIn("owner_consent_missing", self.call("admission", self.job, code=3)["holds"])
        for idx, val in [(1, "other"), (3, str(self.expiry-10))]:
            changed = self.args.copy()
            changed[idx] = val
            self.call("approve-coding", *changed, plan["digest"], code=2)
        self.call("approve-coding", *self.args, preview["payload_digest"], code=2)
        self.assertFalse(self.path.exists())
        r = self.call("approve-coding", *self.args, plan["digest"])
        self.assertFalse(r["admitted"])
        self.assertEqual(r["consent"], sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(json.loads(self.path.read_bytes())["terms"], t)
        self.call("approve-coding", *self.args, plan["digest"], code=2)
        self.call("dispatch", self.job, "fixture-v1", code=2)
        self.call("collect", self.job, code=2)
        self.assertFalse((self.job / "launch.json").exists())

    def test_concurrent_approval(self):
        cmd = [CLI, "work", "approve-coding", *self.args, self.plan()["digest"], "--json"]
        with sp.Popen(cmd, stdout=sp.PIPE) as first:
            second = sp.run(cmd, capture_output=True, timeout=10)
            first.communicate(timeout=10)
        self.assertEqual(sorted([first.returncode, second.returncode]), [0, 2])
        self.assertTrue(self.path.exists())

    def test_no_launch_even_with_green_snapshot(self):
        data = self.snapshot()
        before = {f: f.read_bytes() for f in self.job.glob("*.json")}
        self.assertEqual(self.observe(data), ["live_admission_not_connected"])
        status = self.call("dispatch-status", self.job, code=3)
        self.assertEqual(self.call("dispatch", self.job, "codex", code=3), status)
        self.assertIn("route_observations_missing", status["holds"])
        self.assertEqual(status["launch"], "not_launched")
        self.assertEqual(before, {f: f.read_bytes() for f in self.job.glob("*.json")})
        self.assertFalse(list(self.inbox.iterdir()))

    def test_evidence_matrix(self):
        data = self.snapshot()
        for field, value, reason in [
            ("observed_at", 1, "stale_or_unbound_observation"),
            ("consent", "a"*64, "stale_or_unbound_observation"),
            ("account.type", "apiKey", "subscription_route"),
            ("automatic_reload_off", False, "billing_unconfirmed"),
            ("paid_fallback_off", None, "billing_unconfirmed"),
            ("limits.ordinaryUsageAllowed", False, "provider_limits_or_credits"),
            ("limits.rateLimitsByLimitId.codex.primary.usedPercent", 21, "provider_limits_or_credits"),
            ("limits.rateLimits.credits.hasCredits", True, "provider_limits_or_credits"),
            ("fleet.most_restrictive_percent", 75, "shared_quota"),
            ("fleet.current", False, "shared_quota"),
            ("fleet.capacity_available", False, "local_capacity"),
            ("session.model", "other", "session_isolation_or_model"),
            ("session.sandbox.networkAccess", True, "session_isolation_or_model"),
            ("session.thread.turns", [{}], "session_isolation_or_model"),
            ("owner_store_inaccessible", False, "session_isolation_or_model"),
            ("fallback_disabled", False, "session_isolation_or_model"),
            ("termination_bounded", False, "termination_unconfirmed"),
            ("prior_work_resolved", False, "settlement_or_unresolved_work"),
        ]:
            with self.subTest(field=field):
                altered = deepcopy(data)
                parent = altered
                keys = field.split(".")
                for k in keys[:-1]:
                    parent = parent[k]
                parent[keys[-1]] = value
                self.assertIn(reason, self.observe(altered))
        unsafe = deepcopy(data)
        unsafe["workspace"] = unsafe["session"]["cwd"] = str(self.job)
        self.assertIn("session_isolation_or_model", self.observe(unsafe))
        both = deepcopy(data)
        for b in (both["limits"]["rateLimits"], both["limits"]["rateLimitsByLimitId"]["codex"]):
            b["secondary"]["usedPercent"] = 75
        self.assertIn("provider_limits_or_credits", self.observe(both))

    def test_drift_and_cancel(self):
        self.approve()
        def holds():
            return self.call("admission", self.job, code=3)["holds"]
        old = self.path.read_bytes()
        record = json.loads(old)
        record["terms"]["model"] = "different"
        self.path.write_text(json.dumps(record))
        self.assertIn("invalid_consent_binding", holds())
        self.path.write_bytes(old)
        self.tool.write_bytes(self.tool.read_bytes()+b"x")
        self.assertIn("terms_changed", holds())
        self.tool.unlink()
        self.assertIn("source_or_harness_unavailable", holds())
        self.call("cancel", self.job, code=3)
        self.assertIn("cancelled", holds())
        self.assertFalse((self.job / "launch.json").exists())

    def test_expired_consent(self):
        self.approve()
        c = json.loads(self.path.read_text())
        now = int(time.time())
        c["terms"]["expires"] = now-1
        c["approved_at"] = now-10
        encoded = json.dumps(c["terms"], separators=(",", ":"), ensure_ascii=False)
        c["reviewed"] = sha256(encoded.encode()).hexdigest()
        self.path.write_text(json.dumps(c))
        holds = self.call("admission", self.job, code=3)["holds"]
        self.assertNotIn("invalid_consent_binding", holds)
        self.assertIn("expired_or_clock_changed", holds)

    def test_local_guard(self):
        fleet = self.tmp / "fleet"
        fleet.write_text(FLEET_STUB)
        fleet.chmod(0o700)
        for rc, label in [(0, "pass"), (75, "hold"), (2, "unknown")]:
            env = dict(os.environ, PATH=str(self.tmp)+":"+os.environ["PATH"], ADMIT=str(rc), HOME=str(self.tmp))
            p = sp.run([CLI.parent / "scripts/check-coding", self.job],
                       capture_output=True, timeout=8, env=env)
            self.assertEqual(p.returncode, 3, p.stderr[:500])
            state = json.loads(p.stdout)
            self.assertFalse(state["admitted"])
            self.assertEqual(state["local_checks"]["fleet"], label)
            self.assertEqual("local_fleet" in state["holds"], rc != 0)
        self.assertFalse((self.job / "launch.json").exists())

    def test_bad_plan(self):
        for expires in (0, int(time.time()) + 700):
            self.call("coding-plan", *self.args[:-1], str(expires), code=2)
        self.tool.write_bytes(b"#!/bin/sh\nexit 1\n")
        self.call("coding-plan", *self.args, code=2)
        self.tool.unlink()
        self.tool.symlink_to(CLI)
        self.call("coding-plan", *self.args, code=2)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
