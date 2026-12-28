"""Independent synthetic counterexamples. No real exporter is assumed."""
import csv
import io
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "experiments/open-investigation/predictions.json").read_text())


def export(row, rule):
    fields = list(row)
    if rule == "reverse":
        fields.reverse()
    elif rule == "descending":
        fields.sort(reverse=True)
    elif rule == "fixed":
        fields = ["name", "id"]
    elif rule == "fixed-three":
        fields = [k for k in ("name", "id", "code") if k in row]
    elif rule != "as-received":
        raise ValueError(rule)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerow(row)
    return stream.getvalue().rstrip("\n")


class BlindInvestigation(unittest.TestCase):
    def test_every_rule_fits_the_original(self):
        root = ROOT / "examples/export"
        baseline, candidate = [(root / f"{name}.csv").read_text().strip()
                               for name in ("baseline", "candidate")]
        row = json.loads((root / "fixture.json").read_text())
        self.assertEqual(export(row, "as-received"), baseline)
        self.assertEqual(list(csv.DictReader(io.StringIO(baseline))),
                         list(csv.DictReader(io.StringIO(candidate))))
        for rule in [*CASE["predictions"], "fixed-three"]:
            self.assertEqual(export(row, rule), candidate)

    def test_predictions_and_field_loss(self):
        for rule, predictions in CASE["predictions"].items():
            for pairs, expected in zip(CASE["inputs"], predictions, strict=True):
                actual = export(dict(pairs), rule)
                self.assertEqual(actual, expected)
                values = next(csv.DictReader(io.StringIO(actual)))
                self.assertEqual("code" not in values, rule == "fixed")
                self.assertTrue(values.items() <= dict(pairs).items())
        # A alone distinguishes the three listed behaviors. B probes order sensitivity.
        self.assertEqual(len({v[0] for v in CASE["predictions"].values()}), 3)

    def test_alias_and_next_discriminator(self):
        for pairs in CASE["inputs"]:
            self.assertEqual(export(dict(pairs), "descending"), export(dict(pairs), "fixed-three"))
        other = {"id": "1", "name": "Alpha", "zip": "Z"}
        self.assertNotEqual(export(other, "descending"), export(other, "fixed-three"))

    def test_upstream_and_exporter_can_be_observationally_identical(self):
        for pairs in CASE["inputs"]:
            row = dict(pairs)
            upstream = dict(reversed(pairs))
            self.assertNotEqual(list(row), list(upstream))
            self.assertEqual(export(upstream, "as-received"), export(row, "reverse"))


if __name__ == "__main__":
    unittest.main()
