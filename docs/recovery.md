# Recover · the two-attempt export pilot

One command takes **at most one step**. This is a deterministic local worker,
not a daemon. It cannot run a supplied command, call a model, publish changes,
or approve its own work.

## Try a restart and a late fixture

Build with `blood build --release -o satori`. From the repository root on
Linux, run the following in a shell. This makes disposable copies and sets a
ten-minute deadline only for this example. The template expires at zero by
default. Commands emit JSON. Inspect the status, not just the exit code:
an expected stop exits 0, while invalid input and I/O errors exit 2.

```sh
bin="$PWD/satori"
demo=$(mktemp -d)
run="$demo/run"
mkdir -m 700 "$run" "$demo/packet"
cp examples/export/{baseline.csv,candidate.csv,packet.json} "$demo/packet/"
cp examples/export/fixture.json "$demo/late.json"
sed "s/\"expires_unix\": 0/\"expires_unix\": $(($(date +%s) + 600))/" \
    examples/export-plan.json > "$run/plan.json"

(
  cd "$demo/packet" || exit 1
  "$bin" step --run "$run" first
  "$bin" status --run "$run"
  "$bin" step --run "$run" second
  cp "$demo/late.json" fixture.json
  "$bin" step --run "$run" third
  "$bin" handoff --run "$run"
)
```

| Call | Expected history | Attempts left |
| --- | --- | ---: |
| first | Comparison blocked: missing fixture | 1 |
| status (fresh process) | Same blocker and reservation | 1 |
| second | Original blocker plus headers differ | 0 |
| third | Exhausted, no new record | 0 |

If the pinned fixture arrives before the second step, comparison takes
priority. Set `allow_header_check` false **before the first step** for a strict
run: the missing fixture then leaves the second attempt unspent. To run
the recovery suite, use `python3 tests/recovery.py -v` after the build.

## Continue an interrupted investigation

A fresh process can take over after the first comparison recorded a missing
fixture. Give it the packet directory and the original absolute run directory.
From the packet directory, run this **instead of** the second step above:

```sh
"$bin" continue --run "$run" --wait 300
```

Restore the pinned fixture from another process using an atomic rename.
The watcher checks once per second, releasing the run lock between checks.
Omit `--wait` or use zero for a single check. This is a foreground command
suitable for a headless session, not a persistent service. It may spend one
existing attempt on the full comparison, never on headers. A manual `step`
can still take the permitted fallback. Whichever wins, the other process
must respect the same ledger. Waiting never extends the delegation.

If the wait ends without pickup, `timeout` leaves the attempt available.
A changed input is not a replacement; restore the pinned bytes. If a claim
has no result, reconcile it rather than trying again. When the comparison
finishes, the command returns the current handoff, also available through
`handoff` later. A byte difference answers whether the exports differ, not
why. The original assessment and owner decision remain independent.

## Read the handoff after a restart

From the packet directory, `satori handoff --run DIR` reads the existing
delegation and current evidence under the run lock. It does not spend an
attempt or write an owner decision. In the walkthrough above the JSON says:

- The first comparison lacked a fixture; the fallback found different headers.
- The fixture is now verified, but the previous comparison used the wrong
  revision. The schema check passed; the cause is still unknown.
- Both attempts were consumed. Ask the owner whether to authorize a new
  comparison on the verified inputs.

The top-level `next_step` is advice for an authorized human, not a command
for automation. An unresolved reservation returns `reconcile` before file
assessment. Input drift returns `hold` with history. Otherwise, reconcile
any pending effect first. The handoff reports the first applicable allowance:
`exhausted`, `expired`, `paused`, `stopped`, or `unspent`.

With a missing fixture, `assessment` is null. Even with `unspent` capacity,
`step` rechecks eligibility and chooses the probe; you cannot select it.

- The worker tries a full comparison first. It can charge an attempt just
  to record that the fixture is missing.
- After that result, if the fixture stays absent, `allow_header_check` must
  be true for a first-line check. Otherwise wait for the pinned fixture.
  The check can spend the last attempt even if the headers are unusable.
- If the pinned fixture returns before dispatch, full comparison takes
  priority. When both uses are possible, request a step only if either is
  acceptable. Neither waiting nor reading the handoff reserves an attempt.

The handoff does not read the private owner store; use the separate owner
review command for that. Worker observations never become passing evidence
automatically.

## What the probes establish

The primary verifies all three file digests and reports whether baseline and
candidate bytes match. It does not generate exports from the fixture. The
fallback compares the first UTF-8 lines, not a general CSV parse. Empty,
blank-headed or non-UTF-8 exports report header unavailable rather than
input changed when their bytes match the pinned digests. Neither
establishes causality. Results are observations in the run history, not
passing evidence automatically injected into an [assessment](assess.md).

The [example plan](../examples/export-plan.json) names one objective and terms,
requires the raw SHA-256 of packet.json and pins the expected file digests.
An absent fixture is therefore distinguishable from a changed one. The worker
checks eligibility against those *expected* inputs, not a claim that a missing
file was verified. Only an incomplete packet missing the csv-diff comparison
qualifies. Pending effects, conflicting evidence and embedded votes cannot
authorize dispatch. A decision store is never an input to this worker.

## When a missing fixture returns

After a recorded missing fixture, an otherwise eligible step checks the
fixture again **before reserving**. No preceding handoff is required.

| Current fixture | What the step does |
| --- | --- |
| Still absent | Use the existing header permission rule. |
| Matches the pin | Reserve for full comparison. |
| Present but different | Return `hold` (exit 0); do not spend or fall back. |
| Lookup failed, unsafe entry or unreadable file | Return an I/O error (exit 2); do not spend or fall back. |

This check can read up to 8 MiB under the run lock on every request. It
precedes reading export files, so a mismatch can hide a separate export
error. A hold does not mean the exports are valid. Rejection before a
claim leaves no request record. Repeating that ID checks conditions anew:
if the fixture disappears again, an authorized header check may spend the
slot instead. Check current status before retrying an uncertain request.

The initial probe still costs an attempt even if the fixture is missing
or changed. After reservation the probe reads its inputs afresh. A late
mismatch or failure does not refund the attempt or switch probes. The run
lock serializes callers, not external file changes; keep inputs stable
during each step.

## Recovery contract

- Keep one private Linux directory per operator-issued delegation. Use an
  absolute path without trailing slash, separate from packet and owner store.
  The directory is the budget boundary, **not** the packet ID or session.
  Do not copy, reset or edit it to resume. The plan allows one or two attempts.
  After the first reservation, even whitespace changes to plan.json invalidate
  the history. Packet drift blocks new work without hiding earlier results.
- Use a fresh request ID for a new step; repeat the same ID after a lost
  response. Valid IDs follow the packet identifier rules. Concurrent callers
  serialize on the run directory. Before probing, the worker publishes and
  syncs a non-replacing claim. Each result binds to the claim digest.
  The reserved staging name is `.satori-event.tmp`.
- The deadline is Unix seconds on the host clock. A file named `paused` in
  the run directory stops admission. Checks occur before work, not mid-read.
  A missing fixture is the only finding that can lead to another step.
  A fallback never replaces or erases the original blocker.
- If status says `reconcile`, inspect the claim. For these two read-only
  probes only, run `satori reconcile --run DIR REQUEST` with the unresolved ID
  to mark it interrupted. This records no success, refunds nothing and stops
  the run. Never infer a missing external effect from a missing acknowledgment.

This assumes trusted, stable files and cooperative processes on a local
filesystem with hard links, directory locking and sync. It is not protection
against a worker able to erase or duplicate its own state. Keep credentials,
real side effects and owner-store access out of this pilot. Live inference
requires a separate admission and billing gate.
