"""Scripted Linux owner sessions; no model, worker launch or proposal execution."""
import fcntl
import json
import os
import select
import subprocess as sp
import time
import unittest

import dispatch
import workspace


class Terminal(unittest.TestCase):
    call = workspace.Workspace.call
    prepare = workspace.Workspace.prepare
    collect = workspace.Workspace.collect
    assign = workspace.Workspace.assign
    inventory = workspace.Workspace.inventory
    register = workspace.Workspace.register
    finish = workspace.Workspace.finish
    browse = workspace.Workspace.browse
    detail = workspace.Workspace.detail

    def setUp(self):
        workspace.Workspace.setUp(self)
        self.cmd = [dispatch.CLI, "workspace", self.store]

    def session(self, lines, code=0):
        p = sp.run(self.cmd, input=lines.encode(), capture_output=True,
                   env={}, timeout=10, cwd=self.tmp)
        self.assertEqual(p.returncode, code, (p.stdout[-500:], p.stderr[:500]))
        return p.stdout.decode()

    def history(self):
        return self.call("history", self.store, "draft")

    def test_visible_count(self):
        self.assertIn("Showing 0 of 0", self.session("q\n"))
        self.finish()
        out = self.session("b\na\nq\n")
        screens = out.split("Owner workspace  /  ")[1:]
        self.assertEqual(len(screens), 3)
        for page, count in zip(screens, (1, 0, 1)):
            self.assertEqual(page.count(f"Showing {count} of 1\n"), 1)
        self.assertIn("No matches", screens[1])
        self.assertEqual(self.history(), [])

    def test_blocker_next_in_list(self):
        self.finish()
        self.assertNotIn("Next:", self.session("q\n"))
        self.file.write_bytes(self.file.read_bytes() + b"// newer checkout\n")
        next_step = self.detail(3)["situation"]["next"]
        hint = "Next: " + json.dumps(next_step)
        out = self.session("n\nb\nq\n")
        all_rows, pending, blocked = out.split("Owner workspace  /  ")[1:]
        for page in (all_rows, blocked):
            self.assertEqual(page.count(hint), 1)
            self.assertLess(page.index(hint), page.index("Showing 1 of 1"))
        self.assertNotIn(hint, pending)
        self.assertIn("Showing 0 of 1", pending)
        self.assertEqual(self.history(), [])

    def test_end_to_end(self):
        self.response.replace(self.drop)
        self.collect()
        before = self.inventory()
        out = self.session(f"+\ndraft\n{self.job}\nyes\nn\n1\nv\ne\n2\nNeeds evidence\nyes\nh\nb\ns\nq\n")
        for marker in ("No situations yet", "Registered draft", "Keep this draft",
                       "Worker claim (unverified)", "review-only example", "Candidate:",
                       "Preview: Request changes", "No execution", "Recorded.",
                       "#1 | Request changes", "Needs evidence", "No matches", "Answered"):
            self.assertIn(marker, out)
        self.assertNotIn("Token:", out)
        self.assertNotIn("inbox/proposal", out)
        self.assertEqual(self.inventory(), before)
        self.assertEqual(self.history()[0]["action"]["kind"], "request_changes")
        reopened = self.session("1\nh\nq\n")
        self.assertIn("Needs evidence", reopened)
        self.assertNotIn("[1] Keep draft", reopened)
        self.assertFalse(self.detail()["decision"]["review"]["authorized"])

    def test_input_never_implies_confirmation(self):
        self.finish()
        for suffix in ("", "yes", "\n", "no\n", "y\n", "yes please\n", "x"*4200+"\nyes\n"):
            with self.subTest(suffix=suffix[:20]):
                out = self.session("1\n1\nUseful\n"+suffix)
                self.assertIn("Preview: Keep draft", out)
                self.assertEqual(self.history(), [])
        self.assertIn("Cancelled", self.session("1\n3\n\nq\n"))
        self.assertIn("Cannot preview", self.session("1\n3\n"+"x"*1537+"\nq\n"))
        self.assertEqual(self.history(), [])

    def test_filter_refresh_and_back(self):
        self.finish()
        out = self.session("0\nn\n1\n4\nyes\nb\nd\n1\n1\nyes\nb\na\nr\n1\n3\nPrivate note\nyes\n1\nReviewed\nyes\nq\n")
        self.assertIn("Choose a listed situation", out)
        self.assertGreaterEqual(out.count("No matches"), 2)
        self.assertEqual([r["action"]["kind"] for r in self.history()],
                         ["defer", "resume", "add_context", "keep_draft"])

    def test_blocked_and_invalid(self):
        self.finish()
        self.file.write_bytes(self.file.read_bytes()+b"// changed\n")
        out = self.session("b\n1\nq\n")
        self.assertIn("Reissue", out)
        self.assertIn("[1] Defer", out)
        self.assertNotIn("Keep draft", out)
        (self.job / "collected.json").write_text("{}")
        out = self.session("b\n1\nq\n")
        self.assertIn("Cannot validate", out)
        self.assertNotIn("Choose action", out)
        self.assertEqual(self.history(), [])

    def test_full_span_and_hostile_text(self):
        replacement = self.original + (b"X"*4095 + "Ω\n".encode() + b"END_OF_CHANGE\x1b[31m")
        self.changed.write_bytes(replacement)
        proposal = self.call("propose", self.assignment, self.changed,
                             "author", "manual", "No test\n[9] Publish\x1b\u202e")
        self.drop.write_text(json.dumps(proposal))
        self.assertTrue(self.collect()["change"]["truncated"])
        self.register()
        out = self.session("1\nv\n\n\nq\n")
        self.assertIn("Enter for more", out)
        self.assertIn("Ω", out)
        self.assertIn("END_OF_CHANGE", out)
        self.assertIn("no final newline", out)
        self.assertIn("End of change", out)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\u202e", out)
        self.assertNotIn("\n[9]", out)
        self.assertEqual(self.history(), [])

    def test_concurrent_change_while_waiting(self):
        self.finish()
        with sp.Popen(self.cmd, env={}, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE) as proc:
            try:
                proc.stdin.write(b"1\n1\nReviewed\n")
                proc.stdin.flush()
                output = b""
                deadline = time.monotonic()+6
                while b"Type yes to record" not in output:
                    self.assertTrue(select.select([proc.stdout], [], [], max(0, deadline-time.monotonic()))[0])
                    block = os.read(proc.stdout.fileno(), 8192)
                    self.assertTrue(block, output[-300:])
                    output += block
                for directory in (self.store, self.job):
                    fd = os.open(directory, os.O_RDONLY)
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    finally:
                        os.close(fd)
                self.session("1\n3\nAnother session\nyes\nq\n")
                out, err = proc.communicate(b"yes\nq\n", timeout=6)
                self.assertEqual(proc.returncode, 0, err)
                self.assertIn(b"Not confirmed", out)
                self.assertEqual([r["action"]["text"] for r in self.history()], ["Another session"])
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_bad_registry_and_registration_cancel(self):
        self.assertIn("Cancelled", self.session(f"+\ndraft\n{self.job}\nno\nq\n"))
        self.assertEqual(self.browse(), [])
        self.store.chmod(0o755)
        self.session("q\n", 2)


if __name__ == "__main__":
    unittest.main()
