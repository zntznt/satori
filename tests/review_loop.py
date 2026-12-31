"""Local fake app-server sessions for conditional review and revision."""
import json
import unittest

import live_turn


class Loop(unittest.TestCase):
    def setUp(self):
        p = self.p = live_turn.Live()
        self.addCleanup(p.doCleanups)
        p.setUp()
        p.wizard()
        self.assertIn("Registered label.", p.drive(p.create + p.submit + "q\n"))
        self.child = p.saved / "label-rev/job"
        self.log = p.tmp / "sent"
        self.start = ("1\nl\nf\nMake pending more precise\n60\nyes\n"
                      "Is the label clear?\nyes\n10\n")
        self.allow = "on revise label-rev\nsend opinion\n"
        self.peer("revise")

    def peer(self, answer, drift=False):
        p = self.p
        p.fake_peer("ok", "opinion", answer, "SATORI_PENDING")
        box = p.tmp / "scripts/codex-box"
        stub = box.read_text().replace('            for event in ', '''            task = json.loads(json.loads(line)["params"]["input"][0]["text"])
            with open(os.environ["HOME"]+"/sent", "a") as sent:
                sent.write(json.dumps(task)+chr(10))
            if task["assignment"]["id"] == "opinion" and DRIFT:
                open(os.environ["HOME"]+"/owner workspace.jobs/label-rev/job/cancelled.json","w").write("{}")
            for event in '''.replace("DRIFT", repr(drift))).replace(': print(json.dumps(event)', ''':
                if event.get("method") == "item/completed" and task["assignment"]["id"] == "label-rev":
                    event["params"]["item"]["text"] = json.dumps(dict(id="label-rev", before="draft",
                        after="pending review", evidence="Not run"))
                print(json.dumps(event)''')
        box.write_text(stub)

    def test_two_turns(self):
        p = self.p
        out = p.drive(self.start + self.allow + "q\n")
        self.assertIn("Registered label-rev.", out)
        review, edit = map(json.loads, self.log.read_text().splitlines())
        self.assertEqual(review["assignment"]["id"], "opinion")
        self.assertEqual(edit["revision"]["feedback"], "Make pending more precise")
        self.assertNotIn("Is the label clear?", json.dumps(edit))
        self.assertNotIn("Not run", json.dumps(edit))
        self.assertEqual(p.call("history", p.store, "label"), [])
        self.assertEqual(p.call("history", p.store, "label-rev"), [])
        self.assertNotIn("[L] Review", p.drive("2\nq\n"))
        self.assertEqual(len(self.log.read_text().splitlines()), 2)

    def test_both_confirmations_required(self):
        out = self.p.drive(self.start + "on revise label-rev\nno\nq\n")
        self.assertIn("Neither turn submitted", out)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.child / "coding-consent.json").exists())
        self.p.drive("1\nl\n10\nyes\nsend opinion\nq\n")
        self.assertFalse(self.log.exists())

    def stop(self, answer, drift=False):
        self.peer(answer, drift)
        self.p.drive(self.start + self.allow + "q\n")
        self.assertEqual(len(self.log.read_text().splitlines()), 1)
        self.assertFalse((self.child / "coding-consent.json").exists())

    def test_meets(self):
        self.stop("meets")

    def test_uncertain(self):
        self.stop("uncertain")

    def test_invalid(self):
        self.stop("proceed")

    def test_cancelled_during_review(self):
        self.stop("revise", True)

    def test_deadline_bounds(self):
        self.p.drive(self.start.replace("\n10\n", "\n11\n") + self.allow + "q\n")
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
