"""Independent permutation oracle; no model calls or live dispatch."""
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def oracle(seq):
    return {
        "reverse": seq[::-1],
        "descending": sorted(seq, reverse=True),
        "name-first": sorted(seq, key=lambda k: k != "name"),
        "rotate": seq[1:] + seq[:1],
        "swap": [seq[1], seq[0], *seq[2:]],
    }


class Investigation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = shutil.copytree(ROOT / "examples/export", Path(tmp.name) / "packet")
        self.observation = self.work / "probe-observation.json"
        self.suggestion = json.loads((ROOT / "experiments/probes/analyst.json").read_text())
        self.packet = json.loads(subprocess.check_output([ROOT / "satori", "preview"],
                                                        cwd=self.work))["packet"]

    def call(self, observe=False, code=0):
        cmd = [ROOT / "satori", "investigate"]
        if observe:
            cmd.append("--observe")
        p = subprocess.run(cmd, cwd=self.work, text=True, capture_output=True,
                           input=json.dumps(self.suggestion), timeout=4)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_menu_and_unpriced_search(self):
        r = self.call()
        self.assertEqual(r["selected"], "four")
        self.assertEqual(r["consistent_with"], [])
        self.assertFalse(r["observed"])
        self.assertEqual([x["distinct"] for x in r["menu"]], [1, 2, 3, 4, 5, 5])
        for entry in r["menu"]:
            groups = {tuple(v) for v in oracle(entry["columns"]).values()}
            self.assertEqual(entry["distinct"], len(groups))
        found = [list(p) for p in itertools.permutations(["id", "name", "age"])
                 if len({tuple(v) for v in oracle(list(p)).values()}) == 5]
        self.assertEqual(found, [["name", "age", "id"]])
        self.assertEqual(r["unpriced"], found)
        self.assertFalse(self.observation.exists())

    def test_all_24_permutations_including_19_outside_the_menu(self):
        fields = ["id", "age", "name", "zip"]
        expected = oracle(fields)
        for order in itertools.permutations(fields):
            obs = dict(packet=self.packet, probe="four", columns=order)
            self.observation.write_text(json.dumps(obs))
            r = self.call(True)
            self.assertTrue(r["observed"])
            self.assertEqual(r["consistent_with"],
                             [k for k, v in expected.items() if tuple(v) == order])
            self.assertEqual(r["assessment"], "incomplete")

    def test_missing_mismatched_or_malformed_observation(self):
        self.call(True, 2)
        sample = dict(packet=self.packet, probe="four", columns=["id", "name", "age", "zip"])
        for patch in [dict(packet="0"*64), dict(probe="mirror"), dict(decision="accept"),
                      dict(columns=["id"]*4), dict(columns=["id", "name", "age", "q"])]:
            self.observation.write_text(json.dumps(dict(sample, **patch)))
            self.call(True, 2)

    def test_refuse_unsupported_analyst_input(self):
        original = json.dumps(self.suggestion)
        for probe in ["mirror", "insert", "repeat", "invented"]:
            self.suggestion["probe"] = probe
            self.call(code=2)
        for change in ["missing", "duplicate", "wrong", "approval", "observation"]:
            self.suggestion = json.loads(original)
            rows = self.suggestion["predictions"]
            if change == "missing":
                rows.pop()
            elif change == "duplicate":
                rows[-1] = rows[0]
            elif change == "wrong":
                rows[1]["columns"].reverse()
            else:
                self.suggestion[change] = "trust me"
            self.call(code=2)

    def test_packet_drift(self):
        (self.work / "fixture.json").write_text("{}")
        self.call(code=2)


if __name__ == "__main__":
    unittest.main()
