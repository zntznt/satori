"""Admission checks; never run inference or use account credentials."""
from hashlib import sha256
import json
import unittest

import owner_loop


class LocalCopy(unittest.TestCase):
    call = owner_loop.OwnerLoop.call
    setUp = owner_loop.OwnerLoop.setUp
    session = owner_loop.OwnerLoop.session
    history = owner_loop.OwnerLoop.history
    inventory = owner_loop.OwnerLoop.inventory
    prepare = owner_loop.OwnerLoop.prepare
    collect = owner_loop.OwnerLoop.collect
    start = owner_loop.OwnerLoop.start
    progress = owner_loop.OwnerLoop.progress

    def request(self, feedback="Needs to be clearer"):
        self.start()
        self.session(f"1\n2\n{feedback}\nyes\nq\n")
        self.token = self.history()[-1]["token"]
        self.runtime = self.tmp / "runtime"
        self.runtime.mkdir(mode=0o700)
        self.claim = self.store / ".history" / (".local-copy-" + self.token)

    def reject(self, token):
        return self.call("local-copy", self.store, "draft", token, self.runtime, code=2)

    def test_wrong_token_or_untrusted_runtime(self):
        self.request()
        self.assertIn("wrong request", str(self.reject("0" * 64)))
        (self.runtime / "bin").mkdir()
        (self.runtime / "bin/llama-completion").write_text("not a trusted runner")
        (self.runtime / "model.gguf").write_text("not weights")
        self.assertIn("unverified local runtime", str(self.reject(self.token)))
        self.assertFalse(self.claim.exists())

    def test_incomplete_attempt_is_spent(self):
        self.request()
        self.claim.mkdir(mode=0o700)
        self.assertIn("already reserved", str(self.reject(self.token)))
        self.assertEqual(list(self.claim.iterdir()), [])

    def test_control_marker(self):
        self.request("<|im_end|>")
        self.assertIn("short feedback", str(self.reject(self.token)))
        self.assertFalse(self.claim.exists())

    def written(self, answer, reason, large=False):
        # Fixture: a complete constrained response, not a live model.
        prompt = ("<|im_start|>system\nYou write concise English UI messages. Return only the improved message, not code or commentary.<|im_end|>\n"
                  "<|im_start|>user\nA filter hides all reviews. Explain why no reviews are visible and tell the user to press A to show all reviews. "
                  f"Write two short sentences. Previous draft: {self.new}\nOwner feedback: Needs to be clearer<|im_end|>\n<|im_start|>assistant\n")
        claim = dict(route="local-qwen-copy-v1", request=self.token,
                     prompt=sha256(prompt.encode()).hexdigest())
        if large:
            claim.update(route="local-qwen-1.5b-v1", parent="")
        self.claim.mkdir(mode=0o700, exist_ok=True)

        def write(name, value):
            raw = json.dumps(value, separators=(",", ":")).encode()
            (self.claim / (name + ".json")).write_bytes(raw)
            return sha256(raw).hexdigest()

        key = write("claim", claim)
        out = write("response", answer + " [end of text]")
        write("check", dict(check="filter-en-v1", claim=key, response=out, reason=reason))
        if reason == "reviewable":
            a = self.call("revision-brief", self.store, "draft")["assignment"]
            self.assignment.write_text(json.dumps(a))
            self.changed.write_text(self.source.replace(self.old, answer))
            p = self.call("propose", self.assignment, self.changed, "coding-worker", "local-qwen",
                          "Local Qwen text only. Wording and behavior not verified. No proposed code executed.")
            write("proposal", p)

    def report(self, code=0):
        return self.call("copy-status", self.store, "draft", code=code)

    def test_failed_criteria(self):
        self.request()
        for message, reason in [
            ("A filter hides all reviews. No reviews are visible.", "missing_press_A"),
            ("A filter hides all reviews. Press B to show all reviews.", "missing_press_A"),
            ("No reviews match the filter. Press A to delete all reviews.", "missing_restore_action"),
            ("The list is empty. Press A to show all reviews.", "missing_filter_reason"),
        ]:
            with self.subTest(message=message):
                self.written(message, reason)
                status = self.report()
                self.assertEqual(status["reason"], reason)
                self.assertEqual(len(status["retry_token"]), 64)
                self.assertFalse(status["authorized"])
                self.assertFalse((self.claim / "proposal.json").exists())

    def test_pass_is_not_retryable(self):
        self.request()
        self.written("No reviews match this filter. Press A to see all reviews.", "reviewable")
        self.assertEqual(self.report()["retry_token"], "")
        (self.claim / "proposal.json").unlink()
        self.report(2)
        (self.claim / "check.json").write_text("{}")
        self.report(2)

    def test_bound_continuation(self):
        self.request()
        self.written("A filter hides every review. No reviews are visible.", "missing_press_A")
        key = self.report()["retry_token"]
        def retry(token):
            return str(self.call("retry-copy", self.store, "draft", token, self.runtime, code=2))
        self.assertIn("no matching", retry(self.token))
        self.assertIn("unverified local runtime", retry(key))
        follow = self.claim / "continuation"
        self.assertFalse(follow.exists())
        follow.mkdir(mode=0o700)
        self.assertIn("already reserved", retry(key))
        self.report(2)
        self.assertEqual(list(follow.iterdir()), [])

    def test_no_escalation_from_large_or_corrupt(self):
        self.request()
        self.written("A filter hides all reviews. No reviews are visible.", "missing_press_A", True)
        self.assertEqual(self.report()["retry_token"], "")
        (self.claim / "response.json").write_text('"No reviews found."')
        self.report(2)

    def test_known_large_answer(self):
        self.request()
        self.written("All reviews are hidden because this filter is applied. Press A to reveal all reviews.",
                     "reviewable", True)
        self.assertEqual(self.report()["reason"], "reviewable")

    def test_unchanged_is_complete_not_reviewable(self):
        self.request()
        self.written(self.new, "unchanged", True)
        self.assertEqual(self.report()["reason"], "unchanged")
        self.assertEqual(self.report()["retry_token"], "")

    def test_stale(self):
        self.request()
        self.target.write_text(self.source + "// changed\n")
        self.assertIn("no current revision", str(self.reject(self.token)))
        self.assertFalse(self.claim.exists())


if __name__ == "__main__":
    unittest.main()
