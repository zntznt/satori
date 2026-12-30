"""Validate frozen author materials; optionally export one isolated reader bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
CASES = [f"cases/{i:02}.json" for i in range(1, 9)]
FILES = CASES + [
    "README.md", "protocol.md", "brief.md", "checklist.md", "follow-up.md",
    "scoring.md", "evaluator/key.md", "evaluator/measurements.csv",
    "evaluator/scores.csv", "validation/check.py",
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in FILES}


def validate():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    require(manifest == {"version": 1, "sha256": fingerprints()}, "freeze mismatch")
    require(sorted(p.name for p in (ROOT / "cases").iterdir()) ==
            [Path(f).name for f in CASES], "case inventory")
    expected = [
        ("S", "SD"), ("SDF", "SD"), ("SDF", "SD"), ("SD", "S"),
        ("SDE", "SE"), ("S", "SD"), ("SD", "SD"), ("SD", "SD"),
    ]
    sources = {}
    cases = []
    for n, (path, (old, new)) in enumerate(zip(CASES, expected), 1):
        data = json.loads((ROOT / path).read_text())
        cases.append(data)
        before, after = data["history"]
        require(before["packet"] == "P" and before["alias"] == "North", path)
        require((after["packet"], after["predecessor"], after["alias"]) ==
                (("P", None, "South") if n == 8 else ("R", "P", "North")), path)
        for snap, ids, target in [(before, old, "C"), (after, new, "C2" if n == 7 else "C")]:
            require(snap["content"] == dict(terms="T1", baseline="B", target=target,
                                             fixture="Q", evidence=list(ids)), path)
        archive = data["external_archive_L"]
        require(set(archive) == set(old + new), path)
        for code, item in archive.items():
            require(item["report"] == sources.setdefault(code, item["report"]), path)
            require(item["report"][:5] <= item["received"] <=
                    (before["time"] if code in old else after["time"]), path)
        receipts = data["owner_receipts"]
        require(len(receipts) == int(n in (4, 5, 7, 8)), path)
        if receipts:
            require("on P (X/T1, B/C/Q, " + "+".join(old) + ")" in receipts[0], path)
        log = data["reservations_G"]
        require(len(log) == (1 if n == 6 else 2), path)
        times = [before["time"]] + [s[:5] for s in receipts + log + data["change_log"]] + [after["time"]]
        require(times == sorted(set(times)) and times[-1] < "12:00", path)
    for left, right, delta in [(1, 6, "reservations_G"), (2, 3, "change_log")]:
        a, b = cases[left - 1], cases[right - 1]
        require({k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == {delta}, delta)
    require(cases[3]["change_log"] == cases[4]["change_log"], "withdrawal mismatch")
    print("Verified 8 histories and", len(FILES), "frozen files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", nargs=3, metavar=("CASE", "ARM", "PRIVATE_PARENT"))
    args = parser.parse_args()
    validate()
    if not args.export:
        return
    case, arm, parent = args.export
    require(case in [Path(p).stem for p in CASES] and arm in ("B", "C"), "case or arm")
    base = Path(parent).resolve(strict=True)
    require(not base.is_relative_to(ROOT.parents[1]), "export outside the checkout")
    out = base / secrets.token_hex(12)
    out.mkdir(mode=0o700)
    mapping = {"brief.md": "brief.md", "records.json": f"cases/{case}.json"}
    if arm == "C":
        mapping["checklist.md"] = "checklist.md"
    for dest, source in mapping.items():
        (out / dest).write_bytes((ROOT / source).read_bytes())
    print(out)


if __name__ == "__main__":
    main()
