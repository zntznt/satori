# Bloodwork 03 · Who gets the last attempt?

**One grant, even after a restart.** Four small Linux programs share an objective
with one remaining attempt. The first run found a double grant that none of the
single-language tests caught. After the fix, 32 same-language races, six mixed
races and 36 forced terminations passed.

Run from this directory with `python3 check.py`. The driver builds the native
candidates sequentially and creates disposable working directories. Do not run
the candidates directly in a project: they replace files named `events` and
`new`. No real project, provider or network is needed.

## What went wrong

Go and Blood both returned `grant`. Each used an exclusive lock, but Blood
0.0.25's `Fs.lock_path("lock")` created the sidecar `.lock.lock`. Linux fdinfo
showed a write lock there while a second process could freely lock `lock`.
The helper takes the path to protect; we gave it the path of the lock itself.

Blood now opens `lock` and locks that descriptor explicitly. Every candidate
locks this stable sibling **before reading** and keeps it through replacement.
Locking the events file itself would leave the lock on the old inode after
rename. At every crash point the driver now tries a nonblocking exclusive lock
on the agreed file and requires contention. This catches the original mistake
even if the two claimants happen to run sequentially.

## What can be recovered?

The authoritative file starts with `objective export v1 attempts=1` and stores
the following lines in order. A and B are attempt IDs, not identities or
credentials. The trusted test driver stands in for a receipt verifier and owner.

| Last line | Reconstructed state | Safe next action |
| --- | --- | --- |
| Header only | open | Grant one claim. |
| claim A | pending A | Check the export destination. Do not spend the attempt again. |
| receipt A | review A | Wait for the owner's decision. |
| accept A | closed A | Report closure. |

A repeated event returns `replay`, never another grant. Conflicting and out-of-order
events are denied. The driver checks each historical prefix in a fresh process,
tries every action for both IDs and checks six malformed histories per candidate.
This reconstructs state, not the reasoning or evidence behind an approval.

For each of the three transitions the driver sends SIGKILL at three barriers:

1. Partial staging write: the old history must survive.
2. Complete staged file, synced and closed before rename: still the old history.
3. Replacement renamed and directory synced, before reply: the new history must
   survive and retry must report replay.

A lost claim reply with **no export** and an interrupted receipt with **an existing
export** both leave the same pending record. The driver uses a separate fixture
file to distinguish them. It holds the first case and supplies a receipt in the
second. This tests refusal to grant again, not exactly-once execution. A real
adapter needs independent evidence tied to the attempt or a human decision.
These are cooperating local processes, not power-loss, network filesystem,
hostile input, distributed consensus or storage exhaustion tests.

## Cost of this fixture

One shared Linux x86-64 run, one CPU quota, 640 MiB memory cap. Build is one
wall-clock observation with existing caches, not a clean toolchain build.
Claim is median elapsed time for seven fresh processes including startup, file
sync and exit. Memory is median Linux VmHWM from seven separate processes paused
after commit, not whole-system or compiler memory.

| Candidate | Build | Claim | Peak RSS through commit |
| --- | ---: | ---: | ---: |
| Python 3.15.3 | none | 19.66 ms | 10,588 KiB |
| Go 1.27.5 | 0.201 s | 1.36 ms | 2,100 KiB |
| Rust 1.101.0 | 0.309 s | 0.80 ms | 1,908 KiB |
| Blood 0.0.25 | 1.571 s | 0.94 ms | 1,812 KiB |

Python needed no build and made a useful independent test driver. Go had the
quickest observed build but repeated error checks and uses Linux-specific
locking. Rust expressed the file lifetime and error path directly. Blood's
effect declarations make filesystem access visible, but its convenient path
helper hid a protocol difference. These are implementation observations, not
developer-time measurements. Small timing differences on a shared host do not
settle the language choice.

**Pilot recommendation:** give one local component responsibility for durable
claims. Keep harnesses behind that boundary rather than letting each implement
locking. Retain these tests as conformance checks. Next, build the
[read-only decision packet reader](../../docs/roadmap.md) before giving any
worker authority. The fixed four-line history here is not a production store.
