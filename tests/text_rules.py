"""Owner-defined data checks. No execution of either input."""
from hashlib import sha256
import json
import unittest

import terminal


class TextRules(unittest.TestCase):
    def setUp(self):
        self.owner = t = terminal.Terminal()
        self.addCleanup(t.doCleanups)
        t.setUp()
        self.rules = t.tmp / "rules.json"
        self.args = ("check-text", self.rules, t.tmp / "before", t.tmp / "after")
        self.args[2].write_bytes(b"TODO")
        self.args[3].write_bytes("## Units\n°C\n## Sources\nlab".encode())
        example = terminal.dispatch.CLI.parent / "examples/verification/study-note.json"
        self.spec = json.loads(example.read_bytes())
        self.rules.write_bytes(example.read_bytes())

    def test_note(self):
        report = self.owner.call(*self.args)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["rules"], sha256(self.rules.read_bytes()).hexdigest())
        self.assertEqual([x["after"] for x in report["checks"]], [1, 1, 0, 4])
        self.assertEqual([x["before"] for x in report["checks"]], [0, 0, 1, 1])
        self.args[3].write_bytes(b"## Units\n## Units\nTODO\n")
        report = self.owner.call(*self.args, code=3)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"][0]["after"], 2)
        self.assertEqual(report["checks"][-1]["after"], 3)

    def test_byte_counts_and_nonoverlap(self):
        self.args[3].write_bytes("ééé\n".encode())
        self.spec["checks"] = [
            dict(id="bytes", metric="bytes", min=7, max=7),
            dict(id="width", metric="max-line-bytes", min=6, max=6),
            dict(id="pair", metric="occurrences", literal="éé", min=1, max=1)]
        self.rules.write_text(json.dumps(self.spec))
        self.assertEqual(self.owner.call(*self.args)["status"], "passed")

    def test_invalid_never_means_pass(self):
        t = self.owner
        item = self.spec["checks"][0]
        for checks in ([], [item, item], [dict(item, metric="shell")],
                       [dict(item, literal="")], [dict(item, command="echo")],
                       [dict(item, max=0)], [dict(item, id="bad\nlabel")]):
            self.rules.write_text(json.dumps(dict(self.spec, checks=checks)))
            t.call(*self.args, code=2)
        self.rules.write_text(json.dumps(self.spec))
        self.args[3].write_bytes(b"\xff")
        t.call(*self.args, code=2)
        self.args[3].write_bytes(b"x"*131073)
        t.call(*self.args, code=2)

    def test_registered_review(self):
        t = self.owner
        entry = t.finish()
        folder = t.store.with_name(t.store.name + ".checks")
        folder.mkdir(mode=0o700)
        path = folder / "draft.json"
        self.spec["checks"] = [dict(id="marker", metric="occurrences",
                                    literal="review-only example", min=1, max=1)]
        path.write_text(json.dumps(self.spec))
        args = ("check-review", t.store, "draft", path)
        report = t.call(*args)
        self.assertEqual(report["review"], entry["revision"])
        self.assertEqual(report["original"], sha256(t.original).hexdigest())
        self.assertEqual(report["draft"], sha256(t.changed.read_bytes()).hexdigest())
        self.assertIn("marker (occurrences): 0 -> 1", t.session("1\nq\n"))
        def briefing():
            return t.call("briefing", t.store)[0]["reviews"][0]["text_checks"]
        self.assertIn("draft passed", briefing())
        path.write_bytes(self.rules.read_bytes())
        self.assertIn("draft failed", briefing())
        self.assertEqual(t.detail()["situation"]["attention"], "needs_review")
        path.write_text("{}")
        self.assertIn("unavailable", briefing())
        path.write_bytes(self.rules.read_bytes())
        t.file.write_bytes(t.file.read_bytes() + b"// changed\n")
        t.call(*args, code=2)
        self.assertIn("unavailable", briefing())
        self.assertEqual(t.history(), [])


if __name__ == "__main__":
    unittest.main()
