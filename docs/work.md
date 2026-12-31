# Verify a Satori revision

Use the Linux Blood CLI to build a private copy of **this repository** and
answer a narrow question: does the text shown by `assess` identify the
same candidate as the JSON report and the actual file? The verifier checks
both the original input and a copy with a newline appended. This catches a
missing, incorrect or hard-coded digest. Passing does not mean the entire
project works or the change is approved.

## Prepare a coding order

Use `work assign-coding` for a single existing text file in any project.
The example below targets this README. To change projects, set `root` to
the absolute project directory and point `order` to your own four-field
JSON file. No Satori sources, Git metadata or build files are required there.

```sh
# From the Satori checkout, with a built release
root="$PWD"
order="$PWD/examples/work/coding.json"
private=$(mktemp -d)
mkdir -m 700 "$private/job"
./satori work assign-coding "$root" intro "$order" --json > "$private/task.json" &&
./satori work prepare "$root" "$private/task.json" "$private/job" native "$(( $(date +%s) + 600 ))" --json &&
./satori work adapter-preview "$private/job" codex --json
```

Stop at preview. This prepares a local packet and displays its fingerprints;
it does **not** send a prompt, run a tool or authorize a change. Inspect
`delivery/assignment.json` and `delivery/source/target.txt` inside the job.
Review the actual contents for sensitive data before considering disclosure.

- `file` is relative (up to 512 bytes). Each component uses 1–96 ASCII
  letters, digits, underscores, hyphens or dots and cannot start with a dot.
  Select a nonblank UTF-8 regular file up to 65,536 bytes without NULs,
  symbolic links or hard links. Use a trusted, stable local directory.
- `objective`, `constraints` and `acceptance` are required single-line text
  (up to 1,536 bytes each). They describe the task, not commands or permissions.
- Version 3 binds the relative path and exact file bytes, **not** a repository
  revision. A changed target requires a new assignment; sibling changes
  are out of scope. Only the assignment and target text form the task payload.
- The adapter requests one exact substitution. Offline tests exercise the
  return into private review. There is no automatic verifier for these
  orders. The Candidate verifier and fixture launcher remain unavailable.

## Define a manual work order

For a new objective, use a small owner-authored JSON file such as
[review-context.json](../examples/work/review-context.json). This order
asks for review context in the dispatch report, not the old Candidate fix.

```sh
umask 077
base=$(pwd -P)
owner=$(mktemp -d)
assignment="$owner/assignment.json"
./satori work assign "$base" review-001 examples/work/review-context.json > "$assignment"
```

The order has exactly four required fields:

- `file`: one existing regular UTF-8 file under the flat `src/*.blood`
  allowlist, up to 128 KiB. No links, nested paths or new files.
- `objective`, `constraints`, `acceptance`: nonblank descriptions, each
  up to 1536 UTF-8 bytes, with no control characters. Use plain text.
  These are directions for review, not executable tests or permissions.

The order and generated assignment are each bounded to 8192 bytes.
Satori supplies the assignment ID from the command, computes the current
base revision and fixes the check to `manual-review-only-v1`. Keep the
generated assignment outside the checkout. A change to any field requires
a new proposal. Do not put secrets in these fields.

Use [manual preparation and collection](worker-dispatch.md#prepare-and-collect-a-manual-job)
or the direct propose/import path below, using the selected file instead
of `src/satori.blood`. The packet still contains the allowlisted snapshot,
not just the target. Review the full replacement. The candidate digest
models changing just the selected file; nothing is applied. Custom orders
cannot use native dispatch, the coding adapter or the Candidate verifier.
They end at human review, even when the target is `src/satori.blood`.

## Exchange a worker proposal

The original `work assign ROOT ID` form is intentionally narrow: add the missing Candidate
line to an older Satori checkout. Use the current CLI, not a binary from
the worker. Set `base` to the absolute path of the original source tree.
Keep a private copy of the assignment and give the worker a copy plus
the corresponding source snapshot. No local paths or source bytes are
embedded in the assignment. Pick a distinct ID for each delegation.

```sh
umask 077
job=$(mktemp -d)
mkdir "$job/inbox"
./satori work assign "$base" digest-001 > "$job/assignment.json"
```

The worker edits a separate copy. On the worker side, set `task` to
the received JSON and `edited` to the complete edited src/satori.blood.
Use the same CLI version. Return only the resulting JSON.

```sh
./satori work propose "$task" "$edited" worker-1 local-editor \
  "Added the Candidate line; not tested" > return.json
```

On the owner side, set `reply` to the received file. Keep the dedicated
inbox outside the checkout and inaccessible to the worker.

```sh
./satori work import "$base" "$job/assignment.json" "$reply" "$job/inbox" --json
jq -j .replacement "$job/inbox/proposal.json" > "$job/review.blood"
diff -u "$base/src/satori.blood" "$job/review.blood"
```

A diff exit code of 1 means differences were found. Review the entire
replacement. Author, origin and evidence are **declarations**, not identity
proof or test results. Treat the contents as untrusted. IDs are up to 96
ASCII letters, digits, hyphens, underscores or dots (no leading dot).
Evidence is nonblank and at most 2048 bytes; the UTF-8 replacement is at
most 128 KiB. For this legacy assignment only src/satori.blood is accepted. This is not a general
patch importer.

Import checks the original assignment and current base, then computes the
proposed revision using the same file manifest as `work brief`. It stores
one normalized proposal, never a runnable brief. Repeat with the same inputs
to recover the review; a conflicting return cannot replace it. Retain the
original assignment separately. Import checks structure and content binding,
not whether the code solves the task. It does not apply, compile, run or
approve anything. Verification requires a separate owner decision.

## Authorize a reviewed proposal

Only proceed for **trusted code** you would run directly. The private
candidate is not a sandbox. Keep the owner inbox and its parents trusted,
outside the source tree, on persistent local storage. Use one inbox per
approval; copying, deleting or restoring private records is not supported.
The inbox lock serializes local callers, not separate copies.

After reviewing the complete replacement above, record the exact
`proposal` digest from the import report independently. Do not recompute
approval from an unreviewed return. Set `reviewed` to those 64 hex digits.
Use the same absolute inbox path throughout.

```sh
inbox="$job/inbox"
deadline=$(( $(date +%s) + 900 ))
./satori work authorize "$base" "$job/assignment.json" "$reviewed" \
  "$deadline" "$inbox" --json > "$job/approval.json"
cat "$job/approval.json"
```

This grants **only** the fixed local comparison, once per revision. It
checks the reviewed bytes against the retained assignment, copies the
approved inputs into `inbox/candidate` with the one replacement and checks
the resulting revision. It does not compile or execute the proposal.
The grant binds the assignment, proposal digest, verifier, original path,
candidate path, both revisions, recipe, deadline and two total attempts.
Keep the printed authorization digest outside the inbox. It identifies
a record, not a signature or a substitute for owner-only filesystem access.

With the trusted compiler exports shown below and a local build slot,
use the approved digest to start or recover the comparison:

```sh
auth=$(jq -er .authorization "$job/approval.json")
./satori work verify "$auth" "$inbox" --json
./satori work handoff "$inbox"
```

Repeat `verify` with the original digest, never `start`, `run` or `resume`.
The first reservation is `verification-a.json`. Its result binds both
that reservation and the authorization digest; B links to A as in a
normal comparison. The handoff reports the authorization digest so a fresh
reader can follow it to `authorization.json` and `proposal.json`.
The owner supplies the compiler and linker at first launch; their digests
are then pinned for B. A changed proposal, stale revision, cancellation
marker or expired deadline prevents a new launch. An uncertain reservation
stays spent. A completed comparison is not approval to apply or merge.

If staging stops before authorization is published, inspect the inbox.
Partial files do not authorize anything. Do not erase records or create
another inbox to retry an uncertain build. Use `work status` or
`work handoff` for read-only inspection.

## Read the owner handoff

In a fresh session, use the original absolute path to the authorized
inbox. No build tools, worker session or new approval are needed to read it.

```sh
./satori work handoff "$inbox"
./satori work handoff "$inbox" --json
```

Start with the overall status and the next action. A recorded pass inside
a stale report is historical, not a current recommendation. If both revisions
passed, this check did not demonstrate an improvement. A missing completion
requires reconciliation, not another attempt. Before the first reservation,
the report distinguishes pending verification from cancellation, expiry,
changed inputs and a missing matching verifier.

For authorized proposals, JSON keeps the comparison fields and adds
`owner.assignment`, `owner.declared` (unverified author, origin and evidence),
the proposal and replacement digests, a finding, limits and
`merge_authorized: false`. Inspect the replacement in the original
`proposal.json`; its source is not embedded in the handoff. Compare the
authorization digest with the one retained outside the inbox. This is a
read of trusted local records, not an independent re-test or a signature.
Inconsistent links return an error rather than an owner decision.

The command waits for the inbox lock. It never launches a worker, builds,
spends attempts or writes a decision. `status`, `verify` and earlier
single-revision and manual pair handoffs keep their existing formats.

## Run one check

Only build trusted code. The private copy prevents accidental edits to the
source; it is **not a sandbox**. The candidate runs as your user. Review
the source first, keep the run directory private and outside the checkout,
and use one canonical run per authorization. Do not run this on a patch
you would not otherwise build and execute locally.

From the Satori root on Linux with Blood 0.0.25, Clang, and jq for the
example below, use an available local build slot. On Codeboy use the native
heavy lock or an approved Fleet slot for the build and start.

```sh
export SATORI_BLOOD="$(readlink -f "$(command -v blood)")"
export BLOOD_CC="$(readlink -f "$(command -v clang)")"
blood build --release -o satori
umask 077
job=$(mktemp -d)
mkdir "$job/run"
./satori work brief "$PWD" > "$job/draft.json"
cat "$job/draft.json"
printf 'Run directory: %s\n' "$job/run"
```

Review the source, revision and check. The generated draft expires at zero.
To authorize exactly one local check for the next ten minutes:

```sh
jq --argjson deadline "$(( $(date +%s) + 600 ))" \
  '.expires_unix = $deadline' "$job/draft.json" > "$job/brief.json"
./satori work start "$job/brief.json" "$job/run"
```

From a fresh process, supply the same absolute run directory. No brief,
compiler or live session is needed for status.

```sh
./satori work status "$job/run"
./satori work status "$job/run" --json
```

Both start and status support `--json`. A completed check reports the
revision and next action. JSON also includes the saved brief, compiler
digest, linker path, build duration, binary digest (when available), and
a bounded build diagnostic on failure. Keep diagnostics private.

## Resume a before/fix comparison

Use two distinct **trusted** source directories. The same check runs on
both, with no patch application, merge or retry. Unlike two separate runs,
one private directory holds the ordered pair, deadline and total allowance.
Keep both source trees available and unchanged. Never resume a ledger from
an untrusted party: the first process records the local build tool paths.

Use the same build and tool exports as above. Set `before` and `after` to
absolute paths. Preview the two revision hashes before approving anything:

```sh
umask 077
pair=$(mktemp -d)
mkdir "$pair/run"
./satori work brief "$before" "$after" > "$pair/draft.json"
cat "$pair/draft.json"
printf 'Save this run path: %s\n' "$pair/run"
```

After reviewing the inputs, give this run two attempts and a deadline.
Use the local build slot for any command that can launch a build.

```sh
jq --argjson deadline "$(( $(date +%s) + 900 ))" \
  '.expires_unix = $deadline' "$pair/draft.json" > "$pair/brief.json"
```

### Run both revisions unattended

For a comparison brief, use one foreground command instead of the manual
steps below. Keep the process running until it prints one final handoff:

```sh
./satori work run "$pair/brief.json" "$pair/run" --json
```

This holds the run lock through both checks. It runs A, reads the saved
evidence, then runs B only if manual resume would permit it. To request
a stop, create `$pair/run/cancelled`; this prevents new launches, not an
already running build. Status and competing callers wait for the lock.

After interruption, repeat **the same command in the same directory**.
The brief must still match every reserved field, including the deadline.
A completed A can lead to B; a reservation without a result stops for
reconciliation. A completed pair returns its current handoff without
rebuilding. An expired or cancelled authorization cannot start new work.
There is no background service. For single revisions use `start` instead.

### Alternative: stop after A

To inspect A before continuing, use the following **instead of** `run`:

```sh
./satori work start "$pair/brief.json" "$pair/run"
./satori work handoff "$pair/run"
```

Start runs **A only**. A completed check, even a failing one, can leave B
`ready` (exit 0). A build failure is a blocker, not evidence of the defect.
With only one authorized attempt, A consumes it and B stays `exhausted`.
A passing A is never evidence for B.

A different process can now take over. Use the saved absolute directory
for `run`; the draft, brief and environment exports are no longer required.

```sh
run="$pair/run"  # in a fresh shell, use the printed path instead
./satori work resume "$run"
./satori work handoff "$run" --json
```

Resume runs **at most B**. Concurrent callers share the lock and see the
same completed result. Status and handoff are read-only views of the same
decision. Both present A and B in order, their recorded outcomes, the
balance and the next action. JSON includes the plan and ordered results.
`remaining` counts unspent slots; only `ready` permits another launch.
An expired or cancelled run stops. A changed source or build makes prior
evidence historical. Missing tools or a changed verifier block continuation.
The verifier and tool executables are pinned by digest, not the entire OS.

The first claim (`work-a.json`) includes both targets; `result-a.json`
binds to that claim. B's claim binds to A's exact result bytes and
`result-b.json` binds to B's claim. Builds live in `a/` and `b/`.
A claim with no result requires reconciliation, even if another slot
remains. A malformed or broken chain is an error. Do not edit these files
to grant another attempt. For older single-revision runs, handoff and
resume both return the existing status; neither can launch more work.

### Wait for an approved fix to return

If A has already run and B's directory is temporarily absent, leave a fresh
process waiting instead of checking the path yourself:

```sh
./satori work resume "$run" --wait 300 --json
```

Use this only for a trusted local before/fix pair. The original run must
already name both revisions. This does not wait for a new draft or approve
different bytes. For a proposal inbox use `work verify AUTH_SHA INBOX`;
this command cannot replace that authorization.

- Positive whole seconds bound pickup, not build duration. Zero is an
  immediate check. The original deadline still applies. The foreground
  process must remain alive; exiting while waiting creates no B claim.
- Publish B by renaming the complete directory into its original location.
  Only an absent directory triggers waiting. A partial tree, a different
  revision or a symlink at B's path stops the waiting command as stale.
- The watcher releases the lock between checks. A handoff may report
  `stale` while the path is absent. A concurrent resume can finish B;
  the watcher then reads its outcome instead of spending again.
- The watcher checks cancellation and expiry, binds A's result, and
  rechecks sources, verifier and tools before reserving B. A missing
  receipt requires reconciliation. Neither timeout nor interruption
  restores a spent attempt. Build temporary files use the private
  attempt directory.

## How to interpret the result

| Status | Meaning |
| --- | --- |
| passed | Both probes agreed and the input and build fingerprints still match. Review the revision. |
| failed | The assessment output did not satisfy this check. Inspect the recorded difference. |
| blocked | The build or probe could not complete. This does not establish a regression. |
| timeout | The requested pickup window ended before this process reserved B. Check the handoff before resuming. |
| stale | Source or build changed or is unavailable. The nested result is historical only. |
| reconcile | There is a claim but no completed record. Inspect the interruption. Do not retry automatically. |

Exit 0 means draft produced, ready for B, or check passed, 3 means a recorded non-pass or
hold, and 2 means invalid input, duplicate start or I/O error. After an I/O
error inspect status before taking any action. A recorded claim always
spends its attempt. A second start in the same directory cannot rerun
the job. A copied brief in a different directory is **not** deduplicated.
There is no scheduler, merge, inference call, automatic retry or release.

## Scope and recovery

The revision hashes names and bytes for `package.blood`, a flat `src/`
of up to 96 Blood files and the four export inputs (1 MiB per file, 69 MiB total including the package).
It includes uncommitted changes to those inputs, not unrelated repository
files. Within each attempt, the runner copies those bytes into `RUN/build`, builds there and
uses `RUN/changed` for the second probe. Keep these files available.
For a pair, substitute the attempt directory for RUN here. The brief names a fixed check, never a command. The trusted compiler must
be a real executable path, not a symlink. Use the resolved Clang path too.

One exclusive directory lock serializes access. The claim is published
before work and the result is linked to its digest. Status takes the same
lock, so it can wait for an active worker. It does not start a subprocess.
A file named `cancelled` in the run directory or an expired deadline
blocks the next launch but cannot stop a process already running. Timeouts
are 90 seconds for the build and 4 seconds per assessment. This is a
single-owner local record, not a tamper-proof store or a cross-host lock.

Run `python3 tests/work.py -v` with the built CLI for the before/fix demo.
It removes the display line in a private copy to reproduce the old behavior,
then verifies the current code with competing starters and a fresh reader.
Python is used only for tests, not the work command.
