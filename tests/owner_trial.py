"""External 5F.2F study instrument. No Satori runtime dependency on Python."""
import difflib
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"
TARGET = "src/terminal.blood"
# Predeclared pairs; neither status messages nor participant answers define truth.
CASES = [
    ("Checklist", "current", "Choose a listed action.", "Enter an action shown above."),
    ("Satori", "extra", "Registration was not confirmed.", "Could not confirm registration."),
    ("Checklist", "drift", "Situation no longer registered.", "This review is no longer registered."),
    ("Satori", "current", "Choose a listed situation or key.", "Enter a review number or a key shown above."),
    ("Checklist", "extra", "Incomplete change. Refresh before reviewing.", "Change incomplete. Refresh before review."),
    ("Satori", "drift", "Review changed. Select it again.", "This review changed. Reopen it from the list."),
]


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build(folder, case):
    arm, kind, old, new = case
    base, job, store = (folder / name for name in ("base", "job", "store"))
    task, edit, spec = (folder / name for name in ("assignment", "edit", "order"))
    folder.mkdir()
    job.mkdir()
    store.mkdir()
    shutil.copytree(ROOT / "src", base / "src")
    shutil.copytree(ROOT / "examples/export", base / "examples/export")
    shutil.copyfile(ROOT / "package.blood", base / "package.blood")

    def work(*args):
        p = subprocess.run([CLI, "work", *args, "--json"], cwd=folder, env={},
                           capture_output=True, timeout=10)
        require(p.returncode == 0, (args[0], p.stdout[:300], p.stderr[:300]))
        return json.loads(p.stdout)

    target = base / TARGET
    source = target.read_text()
    require(source.count(old) == 1, old)
    line = source[:source.index(old)].count("\n") + 1
    order = dict(file=TARGET, objective="Clarify the workspace notice.",
                 constraints=f"Only change the message on line {line}.",
                 acceptance="Keep its meaning and use plain language.")
    write(spec, order)
    assignment = work("assign", base, "notice", spec)
    write(task, assignment)
    until = str(int(time.time()) + 600)
    work("prepare", base, task, job, "manual", until)
    lines = source.replace(old, new).splitlines(True)
    if kind == "extra":
        lines.insert(line + 1, "    // workspace notice\n")
    edit.write_text("".join(lines))
    claim = "Reworded the notice. No tests run."
    write(job / "drop/return.json", work("propose", task, edit, "fixture", "manual", claim))
    work("collect", job)
    work("register", store, "draft", job)
    for action, value in (("plan_scope_check", f"{line}:{line}"),
                          ("allow_scope_check", until), ("keep_draft", "Clearer wording")):
        args = (store, "draft", action, value)
        token = work("preview-intervention", *args)["receipt"]["token"]
        work("intervene", *args, token)
    report = work("eligibility", store, "draft")
    expected = "mismatch" if kind == "extra" else "pass"
    require(report["permission"] == "consumed" and report["outcome"] == expected, report)
    if kind == "drift":
        target.write_text(source.replace(old, "Notice updated independently."))
    current = work("brief", base)["revision"]
    require((current != assignment["base"]) == (kind == "drift"), "base mismatch")
    menu = subprocess.run([CLI, "workspace", store], cwd=folder, env={}, check=True,
                          input="1\ne\nv\nq\n", text=True, capture_output=True, timeout=10).stdout
    diff = "".join(difflib.unified_diff(source.splitlines(True), lines, "original", "draft", n=1))
    manual = f"""Brief: {order['objective']} {order['constraints']}
Acceptance: {order['acceptance']} File: {TARGET}
Return (manual, integrity checked): {claim}
Owner: keep draft — Clearer wording. Preference only.
One frozen line-scope comparison: {report['outcome']} ({report['permission']}).
No execution or merge grant.
Reviewed base: {assignment['base']}
Current base:  {current}
{diff}
Checklist: compare versions, inspect edits, check evidence and permissions."""
    (folder / "manual").write_text(manual)
    (folder / "menu").write_text(menu)
    # Quote the shipped detail and V view, not prompts or repeated menus.
    header = "SATORI  /  draft  |  "
    span = "Complete changed span"
    detail = header + menu.split(header, 1)[1].split("\n[", 1)[0]
    change = span + menu.split(span, 1)[1].split("End of change.", 1)[0]
    health = "stale" if kind == "drift" else "current"
    require(header + health in detail and "Comparison: " + expected in detail
            and old in change and new in change
            and ("// workspace notice" in change) == (kind == "extra"), "unexpected view")
    return detail + "\n" + change if arm == "Satori" else manual


def prepare(root):
    root.mkdir(mode=0o700)
    cards = []
    for i, case in enumerate(CASES, 1):
        cards.append([case[0], build(root / str(i), case)])
    write(root / "cards.json", cards)
    print("Prepared. Cards SHA-256:", sha256((root / "cards.json").read_bytes()).hexdigest())


BRIEF = """
You are returning to six separate reviews, one at a time.
An earlier reviewer wanted to keep each draft and allowed ONE comparison
of edits outside the specified line. You now decide what should happen next.

Read each handoff (Satori excerpt or checklist). At the prompts:
  1. Recommend the next action in a few words. Nothing will be executed.
  2. Describe what changed and what the check found.
  3. Say what remains uncertain and what permission, if any, is left.
Short phrases are fine. Say 'unsure' rather than guessing. Work on your own.
Use only the displayed information. No commands or menu navigation needed.

Timing starts when you press Enter to open a case. No deadline or stopwatch.
Only submitted answers, round events and elapsed times are saved locally.
Take breaks BEFORE opening a case. Ctrl-C pauses; rerun to resume.
An interrupted case is marked and won't count as a clean timing.
"""


def answer(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Enter a short answer or 'unsure'.")


def run(root):
    cards = json.loads((root / "cards.json").read_bytes())
    with (root / "events.jsonl").open("a+") as log:
        fcntl.flock(log, fcntl.LOCK_EX | fcntl.LOCK_NB)
        log.seek(0)
        history = [json.loads(row) for row in log]

        def record(**event):
            log.write(json.dumps(event) + "\n")
            log.flush()
            os.fsync(log.fileno())

        print(BRIEF)
        for i, (arm, card) in enumerate(cards, 1):
            prior = [e for e in history if e["case"] == i]
            if any(e["event"] == "answer" for e in prior):
                continue
            if input(f"Case {i}/{len(cards)} · {arm} · Enter to open, Q to pause > ").strip():
                print("Paused. Repeat the command to resume.")
                return
            record(case=i, event="open", arm=arm)
            start = time.monotonic()
            print("\n" + card + "\n")
            action = answer("1. What should happen next? > ")
            decision = time.monotonic()
            outcome = answer("2. What changed and what did the check find? > ")
            limits = answer("3. What's uncertain and what permission remains? > ")
            record(case=i, event="answer", arm=arm, interrupted=bool(prior),
                   action=action, outcome=outcome, limits=limits,
                   decision_s=round(decision-start, 3),
                   total_s=round(time.monotonic()-start, 3))
            print("Saved. Timing stopped.\n")
        print("Finished. Tell the facilitator you finished. No need to paste answers.")


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) != 3 or sys.argv[1] not in ("prepare", "run"):
        sys.exit("Usage: owner_trial.py prepare|run PRIVATE_DIRECTORY")
    try:
        {"prepare": prepare, "run": run}[sys.argv[1]](Path(sys.argv[2]).resolve())
    except (KeyboardInterrupt, EOFError):
        print("\nPaused. Repeat the command to resume.")
    except BlockingIOError:
        sys.exit("Trial already open in another terminal.")
