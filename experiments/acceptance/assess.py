"""Decision exercise on trusted, well-formed cases; not an authorization service."""
import json
import sys


def assess(case):
    agreement = case["agreement"]
    required = agreement["requires"]
    if not required:
        return "invalid"
    if case["pending"]:
        return "reconcile"

    def matches(item):
        return all(item[k] == agreement[k] for k in ("objective", "terms", "subject"))

    outcomes = {key: set() for key in required}
    for item in case["evidence"]:
        key = item["criterion"]
        if (item["current"] and matches(item)
                and required.get(key) == item["source"]):
            outcomes[key].add(item["verdict"])

    if any({"pass", "fail"} <= values for values in outcomes.values()):
        return "conflict"
    if any("fail" in values for values in outcomes.values()):
        return "failed"
    if any(values != {"pass"} for values in outcomes.values()):
        return "incomplete"

    vote = case["decision"]
    if not (vote and matches(vote) and vote["packet"] == agreement["packet"]
            and vote["actor"] == agreement["owner"]):
        return "review"
    return {"accept": "close", "reject": "rejected"}.get(vote["choice"], "review")


if __name__ == "__main__":
    for line in sys.stdin:
        print(assess(json.loads(line)))
