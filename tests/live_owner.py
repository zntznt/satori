"""Opt-in Linux owner exercise. The Blood CLI owns every grant and turn."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

from live_stop import sample

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "satori"
RUN = ROOT / "session"
STORE = RUN / "workspace"
LOG = RUN / "activity"
HEAVY = Path.home() / ".local/bin/heavy"
OLD = "No matches. Choose A for all situations."
# Actual first answer from 5F.2D.3, not a result of this session.
PRIOR = "A filter hides all reviews. No reviews are visible."


def work(*args):
    p = sp.run([CLI, "work", *args, "--json"], cwd=RUN, env={}, capture_output=True,
               timeout=15)
    if p.returncode:
        raise SystemExit(f"{args[0]} refused: {p.stdout[:300]!r} {p.stderr[:200]!r}")
    return json.loads(p.stdout)


def setup():
    RUN.mkdir()
    STORE.mkdir()
    base, job = RUN / "base", RUN / "job"
    job.mkdir()
    for path in ("src", "examples/export"):
        shutil.copytree(ROOT / path, base / path)
    shutil.copyfile(ROOT / "package.blood", base / "package.blood")
    target = "src/terminal.blood"
    source = (base / target).read_text()
    if source.count(OLD) != 1:
        sys.exit("Source changed. Recheck task.")
    line = source[:source.index(OLD)].count("\n") + 1
    order, task, draft = RUN / "order", RUN / "assignment", RUN / "draft"
    order.write_text(json.dumps(dict(file=target,
        objective="Help the owner recover from an empty filter.",
        constraints=f"Only change the empty-filter notice on line {line}.",
        acceptance="Explain why the list is empty and which key restores all reviews.")))
    task.write_text(json.dumps(work("assign", base, "filter", order)))
    work("prepare", base, task, job, "manual", str(int(time.time()) + 600))
    draft.write_text(source.replace(OLD, PRIOR))
    proposal = work("propose", task, draft, "prior", "manual",
                    "Earlier local model wording, manually imported. Not tested.")
    (job / "drop/return.json").write_text(json.dumps(proposal))
    work("collect", job)
    work("register", STORE, "draft", job)
    print("Private review ready. No policy or inference yet.")


def request():
    print("Satori · src/terminal.blood · Empty filter notice")
    print("Current:", OLD, "\nEarlier local draft:", PRIOR)
    print("Goal: explain the empty list and how to restore all reviews with A.")
    print("Your feedback stays local. One Qwen 0.5B turn, then 1.5B only for a")
    print("correctable wording miss. No execution of edits, upload or merge.")
    text = input("What should the model improve? (blank exits) > ").strip()
    if not text or not text.isprintable() or len(text.encode()) > 256 or "<|" in text:
        sys.exit("Not submitted. Use 1–256 bytes of plain feedback.")
    policy = ("revision-policy", STORE, "draft")
    if work(*policy)["status"] == "unbound":
        spec = ROOT / "examples/work/revision-local.json"
        until = str(int(time.time()) + 1800)
        token = work(*policy, spec, until)["receipt"]["token"]
        work(*policy, spec, until, token)
    arm = ("arm-correction", STORE, "draft")
    grant = work(*arm)
    if grant["status"] == "preview":
        work(*arm, grant["token"])
    args = (STORE, "draft", "request_changes", text)
    receipt = work("preview-intervention", *args)["receipt"]
    action = receipt["action"]
    if action["version"] != "owner-intervention-v5" or receipt["intent"]["blocker"]:
        sys.exit("No eligible two-turn request. Not submitted.")
    print(action["effect"], "\nFeedback:", json.dumps(text))
    if input("Type yes to submit and start local inference > ") != "yes":
        sys.exit("No request sent. The unused local policy remains bound until expiry.")
    work("intervene", *args, receipt["token"])
    return receipt["token"]


def observe(token, small, large):
    """Inside the host guard. Observe only our own controller's native children."""
    cmd = [CLI, "work", "controller", STORE, "draft", small, "0", large, "--json"]
    turn = STORE / ".history" / (".turn-" + token)
    start = time.monotonic()
    seen = set()

    def emit(label):
        print(f"{time.monotonic()-start:5.1f}s  {label}", flush=True)

    emit("Host admitted the job. Starting Satori controller.")
    with (RUN / "controller.out").open("xb") as out, (RUN / "controller.err").open("xb") as err:
        with sp.Popen(cmd, cwd=RUN, env={}, stdin=sp.DEVNULL, stdout=out, stderr=err) as p:
            while True:
                done = p.poll() is not None
                for name, path, runtime in [("0.5B", turn, small), ("1.5B", turn / "correction", large)]:
                    if not (path / "claim.json").is_file():
                        continue
                    if name not in seen:
                        emit(f"Qwen {name} · attempt reserved")
                        seen.add(name)
                    if not done and not (path / "result.json").exists():
                        try:
                            active = sample(p.pid, runtime)
                        except OSError:
                            active = None
                        if active:
                            cpu = active[1] / os.sysconf("SC_CLK_TCK")
                            emit(f"Qwen {name} · weights mapped · process CPU {cpu:.2f}s")
                    check = path / "evaluation.json"
                    if check.is_file() and check not in seen:
                        assessment = json.loads(check.read_bytes())
                        raw = json.loads((path / "response.json").read_bytes())
                        emit(f"Qwen {name} returned: " + json.dumps(raw.removesuffix(" [end of text]")))
                        emit("Wording check: " + json.dumps(assessment["reason"]))
                        seen.add(check)
                if done:
                    break
                time.sleep(.4)
    emit(f"Controller exited ({p.returncode}).")


def guarded(token, small, large):
    cmd = [HEAVY, sys.executable, "-Bu", __file__, "observe", token, small, large]
    with LOG.open("a") as out:
        code = sp.run(cmd, cwd=RUN, stdin=sp.DEVNULL, stdout=out, stderr=out).returncode
    (RUN / "exit").write_text(str(code))


def show():
    rows = work("situations", STORE)
    parent = next(r for r in rows if r["id"] == "draft")
    progress = parent.get("progress")
    if progress:
        print("Satori:", progress["status"], "· attempts spent:", progress["attempts_used"])
        print(progress["next"])
    for row in rows:
        if row["id"].startswith("rev-"):
            view = work("situation", STORE, row["id"])["decision"]["change"]
            print("Review only · src/terminal.blood")
            for sign, field in [("-", "before"), ("+", "after")]:
                print(sign, json.dumps(view[field]))
    if input("Enter to leave, W for the real Satori workspace > ").lower() == "w":
        sp.run([CLI, "workspace", STORE], cwd=RUN, env={})


def watch():
    print("Activity from this run · Ctrl-C leaves the viewer, not the worker.")
    print("Use the same command to return; use 'workspace' to inspect or stop.")
    with LOG.open() as stream, (RUN / "observer.lock").open("a") as lease:
        while True:
            done = (RUN / "exit").exists()
            print(stream.read(), end="", flush=True)
            if done:
                break
            try:
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                time.sleep(.3)
                continue
            if not (RUN / "exit").exists():
                print("Observer unavailable. Check workspace; no automatic restart.")
                return show()
    code = (RUN / "exit").read_text()
    if code != "0":
        print("Host guard or observer stopped:", code)
    show()


def start(small, large):
    with (RUN / "owner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not LOG.exists():
            if not all((p / "model.gguf").is_file() for p in (small, large)):
                sys.exit("Missing local model. Not submitted.")
            if work("history", STORE, "draft"):
                sys.exit("Decision already exists. Inspect workspace; no automatic retry.")
            token = request()
            with (RUN / "observer.lock").open("a") as lease:
                fcntl.flock(lease, fcntl.LOCK_EX)
                LOG.write_text("Request recorded. Waiting for the Codeboy resource guard.\n")
                sp.Popen([sys.executable, "-Bu", __file__, "guard", token, small, large],
                         cwd=RUN, start_new_session=True, stdin=sp.DEVNULL,
                         pass_fds=(lease.fileno(),), stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    watch()


if __name__ == "__main__":
    os.umask(0o077)
    mode, *args = sys.argv[1:]
    try:
        if mode == "setup":
            setup()
        elif mode == "workspace":
            sys.exit(sp.call([CLI, "workspace", STORE], cwd=RUN, env={}))
        elif mode == "start":
            start(*map(Path, args))
        elif mode == "guard":
            guarded(*args)
        elif mode == "observe" and os.environ.get("CODEBOY_HEAVY_SCOPE") == "1":
            observe(args[0], Path(args[1]), Path(args[2]))
        else:
            sys.exit("Use setup, start SMALL LARGE, or workspace.")
    except KeyboardInterrupt:
        print("\nViewer closed. Reopen to inspect progress.")
