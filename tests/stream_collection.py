"""The real collector speaking to disposable local peers. No provider or network."""
import json
import unittest

import live_turn


class Streams(unittest.TestCase):
    def setUp(self):
        self.p = p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.fixture()
        self.path = p.job / "stream-policy.json"
        self.stats = p.job / "live-stream.json"
        self.noise = dict(method="item/agentMessage/delta", params=dict(delta="PRIVATE"))

    def limits(self, **values):
        policy = dict(version="stream-policy-v1", max_frames=8192, max_events=512,
                      max_bytes=8388608)
        self.path.write_text(json.dumps({**policy, **values}))

    def collect(self, transform, reason=None, **peer):
        p = self.p
        p.fake_peer("ok", transform=transform, **peer)
        p.run_job(3 if reason else 0)
        status = p.status(3 if reason else 0)
        if reason:
            self.assertIn(reason + ":", status["next"])
            self.assertFalse((p.job / "live-ready.json").exists())
            self.assertFalse(list((p.job / "inbox").iterdir()))
        else:
            self.assertEqual(status["status"], "review")
        self.assertEqual(p.wire.read_bytes().count(b'"method":"turn/start"'), 1)
        self.assertTrue(status["turn_spent"])
        self.assertIn("Stream (advisory)", status["next"])
        text = self.stats.read_text()
        for omitted in ["PRIVATE", "private-thread", "pending", "draft", "turn/completed"]:
            self.assertNotIn(omitted, text)
        return json.loads(text)

    def test_noisy_success_and_advisory_only(self):
        s = self.collect(lambda e: e[:1] + [self.noise]*3000 + e[1:], after="x"*3500)
        self.assertEqual((s["frames"], s["events"], s["skipped"]), (3003, 3, 3000))
        self.assertTrue(s["answer_seen"] and s["usage_seen"] and s["completion_seen"])
        for changed in [dict(seal="0"*64), dict(frames=1), dict(extra="PRIVATE")]:
            self.stats.write_text(json.dumps({**s, **changed}))
            status = self.p.status(0)
            self.assertEqual(status["status"], "review")
            self.assertNotIn("Stream (advisory)", status["next"])
        self.stats.unlink()
        self.assertEqual(self.p.status(0)["status"], "review")

    def test_inclusive_limits(self):
        def exact(events):
            frames = [self.noise] + events[1:]
            self.length = sum(len(json.dumps(x).encode())+1 for x in frames)
            self.limits(max_frames=4, max_events=3, max_bytes=self.length)
            return events[:1] + frames
        self.assertEqual(self.collect(exact)["bytes"], self.length)

    def test_pre_ack_facts_charged_once(self):
        self.limits(max_events=1, max_frames=1)
        s = self.collect(lambda e: [e[1], e[2], e[0], e[3]])
        self.assertEqual((s["frames"], s["events"]), (1, 1))
        self.assertTrue(s["answer_seen"] and s["usage_seen"] and s["completion_seen"])

    def test_noise_limit(self):
        self.limits(max_frames=16)
        s = self.collect(lambda e: e[:1]+[self.noise]*16+e[1:], "events/transport_limit")
        self.assertEqual((s["frames"], s["events"], s["skipped"]), (16, 0, 16))
        self.assertFalse(s["completion_seen"])

    def test_byte_limit_mid_frame(self):
        self.limits(max_bytes=11)
        s = self.collect(lambda e: e, "events/byte_limit")
        self.assertEqual((s["frames"], s["bytes"]), (0, 11))

    def test_meaningful_limit(self):
        self.limits(max_events=2)
        s = self.collect(lambda e: e, "events/meaningful_limit")
        self.assertEqual(s["events"], 2)
        self.assertTrue(s["answer_seen"] and s["usage_seen"])
        self.assertFalse(s["completion_seen"])

    def test_no_ack(self):
        self.collect(lambda e: [self.noise]*64 + e, "ack/ack_limit")

    def test_duplicate_after_noise(self):
        self.collect(lambda e: e[:2]+[self.noise]*600+e[1:], "events/duplicate_answer")

    def test_conflicting_usage_after_noise(self):
        def changed(e):
            bad = json.loads(json.dumps(e[2]))
            for u in bad["params"]["tokenUsage"].values():
                u.update(totalTokens=119, inputTokens=79)
            return e[:3]+[self.noise]*600+[bad, e[3]]
        self.collect(changed, "events/usage_conflict")

    def test_legacy_failure_still_readable(self):
        self.limits(max_frames=1)
        self.collect(lambda e: e, "events/transport_limit")
        path = self.p.job / "live-failure.json"
        old = json.loads(path.read_text())
        old["reason"] = "event_limit"
        path.write_text(json.dumps(old))
        self.stats.unlink()
        self.assertIn("events/event_limit", self.p.status()["next"])

    def test_oversize_noise_still_fails(self):
        self.noise["params"]["delta"] = "x"*131072
        self.collect(lambda e: e[:1]+[self.noise]+e[1:], "events/frame_limit")

    def test_invalid_policy_no_claim(self):
        p = self.p
        for changes in [dict(max_events=513), dict(max_frames=32769), dict(max_bytes=67108865),
                        dict(max_bytes=0), dict(max_frames=-1), dict(version="bad"), dict(extra=1)]:
            self.limits(**changes)
            p.call("live-preview", *p.guard_args, code=2)
        self.path.unlink()
        self.path.symlink_to(p.tmp / "missing")
        p.call("live-claim", *p.guard_args, code=2)
        self.assertFalse((p.job / "coding-guard.json").exists())
        self.assertFalse(p.wire.exists())


class Preview(unittest.TestCase):
    def test_rejected_before_consent(self):
        p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        p.drive(p.create + "q\n")
        (p.job / "stream-policy.json").write_text("{}")
        self.assertIn("Invalid stream-policy.json", p.drive(p.submit + "q\n"))
        self.assertFalse((p.job / "coding-consent.json").exists())
        self.assertFalse(p.wire.exists())


if __name__ == "__main__":
    unittest.main()
