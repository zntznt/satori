"""Extra review tests, Linux. Build only a disposable instrumented source copy."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import check as peer


def instrument(root):
    source = root / "build"
    source.mkdir()
    shutil.copyfile("blood/package.blood", source / "package.blood")
    shutil.copytree("blood/src", source / "src")

    def edit(file, before, after):
        path = source / "src" / file
        raw = path.read_text()
        peer.require(raw.count(before) == 1, f"checkpoint no longer locatable: {file}")
        path.write_text(raw.replace(before, after))

    # Pause on stdin after reservation sync but before the final permit check.
    # A separate mutation deliberately breaks the digest of follow-up requests.
    boundary = '    publish(dir, "$stem.reserved", claim)?'
    edit("probe.blood", boundary, boundary + '''
    if std.sys.Fs.exists("$dir/pause-send")? && receive()?.is_empty() { return 3 }''')
    edit("probe.blood", "content: hash(text)", '''content: if id == "f1" && std.sys.Fs.exists("$dir/mutate")? {
            a.permit.input.clone()
        } else { hash(text) }''')

    # Block after visible link and before stage removal and directory sync.
    edit("ledger.blood", "text: str) needs { std.sys.Fs }",
         "text: str) needs { std.sys.Fs, std.sys.Stdio }")
    boundary = "    std.sys.Fs.remove(tmp)?\n    std.sys.Fs.sync_dir_os"
    edit("ledger.blood", boundary, '''    if path == "$dir/i4.lock" && std.sys.Fs.exists("$dir/pause-link")? {
        if receive()?.is_empty() { return }
    }
''' + boundary)
    subprocess.run(["blood", "build", "--release", "-o", "probe"], cwd=source,
                   timeout=90, check=True)
    return source / "probe"


def before_send(d):
    (d / "pause-send").touch()
    with peer.child(d) as p:
        peer.start(p)
        peer.send(p, peer.READY)
        peer.await_file(p, d / "i1.reserved")
        (d / "cancelled").touch()
        peer.send(p, {})
        peer.finish(p)
    (d / "cancelled").unlink()
    peer.incomplete(d, (d / "i1.reserved").read_bytes())


def after_link(d):
    peer.lock_initials(d, 3)
    (d / "pause-link").touch()
    with peer.child(d, "i4") as p:
        peer.start(p)
        peer.turn(p, d, "i4")
        for frame in (dict(peer.FINAL, text=peer.answer_for(d, "i4")), peer.USAGE, peer.DONE):
            peer.send(p, frame)
        peer.await_file(p, d / "i4.lock")
        peer.require((d / ".exchange-stage").samefile(d / "i4.lock"), "missed link point")
        p.kill()
        p.wait(timeout=4)
    peer.refuse(d, "i4")
    peer.success(d, "f4")


def detect_mutation(d):
    peer.lock_initials(d)
    (d / "mutate").touch()
    try:
        peer.success(d, "f1")
    except AssertionError as exc:
        if str(exc) == "wrong reservation binding":
            return
        raise
    raise AssertionError("insensitive to wrong follow-up digest")


def expiry(d):
    # Previous authority may expire without invalidating a locked answer.
    deadline = int(time.time()) + 3
    peer.patch(d, expires=deadline)
    peer.lock_initials(d)
    time.sleep(max(0, deadline - time.time()) + .05)
    peer.success(d, "f1")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        peer.PROBE = instrument(root)
        for test in (before_send, after_link, detect_mutation, expiry):
            test(peer.fixture(root / test.__name__))
            print(test.__name__, "PASS", flush=True)
