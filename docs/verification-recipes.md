# Verification recipes · 5D.6C.1

**A preview is not a grant, test result or runnable job.** The planner
reads a current, registered contained coding draft (including a linked
revision). It identifies the two sets of bytes to compare without staging,
building, contacting a provider, changing owner history or executing the
proposal. The legacy Candidate verifier is unchanged and still rejects
these drafts.

From the Satori checkout, substitute your private workspace and review ID:

```sh
./satori work verification-plan "$store" decision-rev examples/verification/terminal.json
./satori work verification-plan "$store" decision-rev examples/verification/terminal.json --json
```

The human view summarizes the comparison. JSON includes every selected
path and both digests. The [target-only recipe](../examples/verification/target.json)
requests one structural check, regardless of language. The [terminal
recipe](../examples/verification/terminal.json) also requests a build,
terminal regressions and a check of decision effects. The last check must
distinguish local feedback from an armed revision and avoid promising an
unavailable scope comparison. A wording test cannot prove comprehension.

## Authoring the recipe

Supply an owner-reviewed, single-link regular JSON file up to 16 KiB.
Unknown fields are rejected. Version 1 uses these fields:

- `version`: `verification-recipe-v1`. `id` and capability names are
  identifiers (1–96 ASCII letters, digits, dots, underscores or hyphens,
  not starting with a dot). Treat them as labels, never commands.
- `files`: exact relative paths. `groups`: up to 16 flat selections by
  project-relative directory and literal dot suffix. No recursive scan,
  globs, hidden components, traversal, links, empty groups or overlapping
  selections. The target is added if not already selected. Up to 128
  inputs, 1 MiB each and 16 MiB total original bytes. Unlisted files
  are outside this comparison.
- `checks`: an ordered list of 1–16 distinct capability IDs. Kinds are
  `inspect`, `build`, and `test`; builds must precede tests. Both sides
  request the same checks. A capability name does not establish that a
  matching implementation exists. No paths to tools, arguments, shell
  fragments or environment overrides are interpreted.
- `requested`: `build` and `run_tests` must match the selected kinds exactly.
  Both `network` and `write_checkout` must be false. These are requests,
  not permissions received.
- `limits`: positive integers. At most 1,800 seconds per side, 65,536 MiB,
  16 CPUs and 1,048,576 output bytes per side. These are recipe format
  bounds, not allocations or overrides of host or Fleet policy.

## Reading the result

The planner validates the registered receipt and current source, then
reads the declared companion files **as they exist now**. The assignment
originally froze only the target, not these companions. For each side it
hashes the sorted sequence of relative path, space, SHA-256 and LF. Only
the target digest changes on the proposed side. The plan digest covers
the exact recipe file hash, parsed recipe, planner binary, review and
proposal identities, target-scoped revisions and both input manifests.

Use a stable owner-controlled checkout. This read is not an atomic snapshot
or a signature. The separate adapter must recheck the plan, resolve every
capability against trusted implementations, pin tools and isolation,
enforce limits and obtain separate execution authority. Never run a
capability by name or repurpose a preview digest as an authorization.
For a preview `runner` is `unresolved`; `authorized`, `executed` and
`verified` are all false.

## Owner-defined text checks

Use this when the acceptance criteria can be measured in text. It works
on UTF-8 files from any project, without building the project, sending a
prompt, or asking the author to install a plugin. For example, the
[study note](../examples/verification/study-note.json) checks for two
heading strings, a length range and no remaining TODOs:

```sh
rules=examples/verification/study-note.json
./satori work check-text "$rules" original.md revised.md
./satori work check-review "$store" "$id" "$rules" --json
```

The second form reads a current registered review's frozen original and
complete proposal, not a screen excerpt. Exit 0 means every **draft**
value falls within its inclusive range, 3 means at least one missed, and
2 means no valid comparison. JSON identifies the exact rule file and
both inputs by digest, plus the review revision when applicable.

To display the checks automatically, set `store` to your private workspace
path and `id` to the registration ID. Copy the rules alongside the store:

```sh
mkdir -m 700 -p "$store.checks"
cp -i "$rules" "$store.checks/$id.json"
./satori work briefing "$store"
```

The review screen and briefing recompute these measurements when opened.
They are not saved verification history. Changing the rules changes the
next reading; removing the file removes the display. Results neither grant
permission nor block an owner decision. A stale review cannot pass.

### Writing a rule set

Use `version: "text-rules-v1"`, a short `id` and 1–16 entries in `checks`.
Each entry has a unique `id`, a `metric`, and integer `min` and `max`
from 0 through 131072. For example, a card art brief could require
`{"id":"foil-layer","metric":"occurrences","literal":"Foil mask:","min":1,"max":1}`.

| Metric | Measurement |
| --- | --- |
| `occurrences` | Exact, case-sensitive, non-overlapping matches of a required 1–256 byte `literal` |
| `bytes` | Total UTF-8 bytes |
| `lines` | LF-delimited lines, including a final unterminated line |
| `max-line-bytes` | Longest line excluding LF, counting CR if present |

Omit `literal` for the other metrics. Use regular, single-link files;
rules are limited to 16 KiB and each input to 128 KiB. No normalization,
pattern language or command execution. A heading inside a quote counts:
these measurements cannot establish scientific validity or artistic quality.

## Per-job test selection

After creating a saved job and **before** granting verification, copy the
[engineering recipe](../examples/verification/engineering.json) into that
job's private directory. Set `store` to the absolute workspace path and
`id` to the saved job ID. From the installed checkout:

```sh
cp -i examples/verification/engineering.json "$store.jobs/$id/verification.json"
```

Keep all three extra entries in `checks`, or remove the ones you don't need:

| Optional capability | Runs on the original and draft |
| --- | --- |
| `assignment-v1` | Assignment exchange and invalid returns |
| `dispatch-v1` | Delivery, collection, deadlines and stale inputs |
| `work-order-v1` | Owner-defined orders, decision views and changed spans |

For example, keep just `work-order-v1` after `decision-effects-v2` for a
review display change. Keep the first four checks in order, inputs, effects
and recipe ID unchanged. You can lower limits, not raise them. Use each
extra at most once. These IDs select installed tests, never shell commands.
The time and output caps cover **all** checks together on each side.

Inspect the selected checks and limits in **J → job → P** or **V** before
sending, or in **T** for an eligible terminal review. The recipe stays
local. Without a job file Satori uses the default terminal recipe. Changing
the recipe bytes after permission invalidates the pinned plan; do not
replace or remove the file while a comparison is pending.

Read `./satori work verification-evidence "$store" "$id"` for the results.
The engineering adapter records each extra suite separately. A failed
candidate suite prevents a passing status. Missing results do not count
as a completed comparison. These comparisons are for review only: the Git
integration tools still require their own matching terminal plan.

## Isolated comparison

On Codeboy, start with the full preview above. Inspect the diff and the
selected local tests and sources. Use a stable, owner-controlled checkout,
toolchain, private workspace and cache, with no concurrent writers.
Manual runs support only `src/terminal.blood`.
For other direct `src/*.blood` files, only a queued comparison bound to a
[preauthorized exact edit](live-codex.md#exact-edit-policies) can run.
Both paths use the same base checks and optional suites described above.

```sh
dir=$(mktemp -d "$HOME/.cache/satori-check.XXXXXXXX")
expiry=$(($(date +%s)+900))
scripts/verify-terminal resolve "$store" decision-rev "$dir" "$expiry"
# Review the resolved plan, effects, tools and limits. Only if authorized:
~/.local/bin/heavy scripts/verify-terminal run "$store" decision-rev "$dir" "$expiry" GRANT_SHA
```

Use grant_digest, not the preview digest. Explicit run is the authorization;
the hash binds the invocation, it is not a secret or a signature. The empty
directory and its inode identify one attempt. Blood rechecks the proposal,
stages only manifest bytes and publishes plan.json. Staging by itself
(`work verification-stage STORE ID RECIPE PLAN_SHA EMPTY_DIR`) never
executes anything. A failed or interrupted attempt with files in it is
spent. Never empty or reuse it. Expiry gates each launch, not completion.

The adapter pins the primary binaries and selected Clang libraries. The
host OS, development headers, Blood standard library, runtime dependencies
and owner account are trusted, not a reproducible image. A transient user
scope checks CPU, memory, zero swap and 64 tasks. Each side gets a separate
timeout, fresh Bubblewrap namespaces without host networking, read-only
inputs and tool mounts, and disposable tmpfs for build and tests. No worker
login, checkout mount, repository metadata or review store enters the box.
Only use for reviewed drafts, not hostile code or untrusted toolchains.

## Comparison evidence

The terminal-linux-v3 and engineering-linux-v1 adapters record both sides, including
failed checks. Exit 0 means both sides passed; exit 1 means at least one
build or check failed. An interrupted, oversized or incomplete pair is
not recorded as a completed comparison. The private run directory holds
bounded .log files (untrusted output) and .result summaries. Earlier v1
runs lack separate test results and are not imported.

Read the history without the run directory or another build:

```sh
./satori work verification-evidence "$store" decision-rev
./satori work verification-evidence "$store" decision-rev --json
```

Each record compares release build, terminal regressions, manual wording
(runtime) and hosted wording (runtime with a simulated peer, **not** a live hosted
test). Failed means the check did not pass; inspect the private logs to
distinguish an assertion from a test error. A failed build skips tests.
No automated verdict about comprehension or whether to merge follows.

The adapter calls the internal verification-record command after both
sides finish. Blood rechecks the current plan, staged file hashes, claim,
outcomes and bounded log hashes. It publishes a content-addressed JSON
record under the private sibling STORE.verification/REVIEW_SHA/ (up to
32 per review, one per grant). The record binds the proposal, input trees,
recipe, plan, tools and grant without copying raw output. Reading validates
the complete inventory against the registered review and proposal. Records
are ordered by digest, not recency; use recorded_unix for the local time.

This is historical, owner-controlled evidence, not a signature. It trusts
the local runner and storage owner; a writer can fabricate or remove
records. It does not attest to the current checkout, authorize another
run, change attention, send feedback, apply a draft or approve a merge.

## Using findings in a revision

In the workspace, open a hosted review. The detail and **E** (Evidence)
screens show original → draft results for a single comparison. A manual
wording pass is not a hosted pass. The latter is a static check, not a
provider session. For multiple comparisons the detail reports the count
instead of treating an arbitrary run as the latest.

To prepare feedback without sending it:

1. Return to the list, choose **J**, and enter the completed job ID.
2. If a linked revision is available and a draft check failed, choose
   **E** (Use failed checks). Pick the comparison by number after checking
   its plan and results. **F** still accepts your own wording. A recorded
   owner change request takes precedence; suggestions cannot replace it.
3. Read the proposed feedback. Cancel if a test error or historical result
   makes it inappropriate. A lifetime and explicit confirmation save only
   the local job. Dispatch requires its own review and confirmation.

Suggestions use fixed descriptions of the terminal adapter's checks,
not captured output. A saved suggestion is ordinary reviewer feedback,
not a new owner decision or a live reference to mutable evidence. The
selected record must still match before saving. Missing or damaged
evidence cannot supply feedback and does not prevent manual review.

### Runtime coverage

The terminal-review-v2 recipe pins the offline peer fixtures and supervisor
alongside the release sources. decision-effects-v2 opens a disposable
contained review using the compiled CLI and simulated account, model and
transport. It checks the displayed decision text and verifies that viewing
the review neither sends another turn nor records a decision. It needs no
provider login or network. Earlier terminal-linux-v2 evidence remains
readable and is explicitly labeled **static**; it cannot qualify a change
for the detached worktree step.

## Preparing a detached change

Use this only with a trusted, clean Satori Git checkout, normal local Git
configuration and hooks, and no concurrent writers. Review the full diff
first. To create a separate working copy for inspection:

```sh
dir=$(mktemp -d "$HOME/.cache/satori-change.XXXXXXXX")
scripts/prepare-terminal preview "$store" effect-preview "$dir"
# Check the base, plan, original and replacement hashes and destination.
scripts/prepare-terminal prepare "$store" effect-preview "$dir" TOKEN_FROM_PREVIEW
git -C "$dir/tree" diff -- src/terminal.blood
```

Preview does not write the change. The token binds the checkout, HEAD,
review, owner history, verification inputs, matching evidence, adapter
and private destination. It is not a signature. Preparation requires a
current review awaiting a decision or kept locally, and all matching v3
runs must pass every candidate check. Failed baseline checks are allowed.
A deferred or rejected review, old static run alone, different inputs,
dirty checkout or reused directory cannot qualify.

Preparation rechecks the review, stages pinned bytes, registers a detached
Git worktree and replaces only its terminal source. The shared Git
repository gains worktree metadata, not a new branch or commit. The
active checkout, owner decision and merge authority are unchanged.
A prepared copy is **not** a sandbox: inspect it, do not run it blindly.
If preparation stops midway, inspect the private directory and
`git worktree list`; never reuse a partial destination.

## Committing to a new local branch

**Keep draft is not commit approval.** After preparing the worktree with
this version of the adapter, inspect the actual diff. Use the same store,
review ID and private directory. If the Git base, adapter, evidence,
owner history or verified inputs changed, prepare a fresh copy instead.

```sh
id=effect-preview
subject='feat(terminal): explain review effects before confirmation'
scripts/prepare-terminal commit-preview "$store" "$id" "$dir" "$subject"
# Only after reviewing the exact diff, subject, branch and hashes:
scripts/prepare-terminal commit "$store" "$id" "$dir" "$subject" PERMIT_FROM_COMMIT_PREVIEW
```

The second command shows the decision again. Type `commit effect-preview`
(for that ID) to authorize **one local commit**. Anything else cancels.
The permit binds the preparation and exact proposed commit; it is not
an identity credential. Run as the trusted repository owner. Use a
single-line conventional subject (100 characters maximum). No automatic
merge, push, active branch update or change to the review disposition.

After confirmation the adapter rechecks the copy and evidence, writes
`decision.json` in the private directory, then invokes normal Git commit
hooks in the detached worktree. It checks the sole parent, changed path,
mode, subject and replacement bytes before creating the new local branch
`satori/ID-REVIEWPREFIX`. It never overwrites an existing branch. On
success `committed.json` identifies the commit and branch.

**Recovery:** a decision without a completion receipt is spent, not proof
that Git made no change. Inspect both files, `git -C "$dir/tree" status`,
`git -C "$dir/tree" log -1` and the named branch. A hook refusal can leave
the draft unchanged; a post-commit mismatch can leave a detached commit.
Never delete the decision or reset/replay the attempt. These are local
receipts, not independently signed attestations.

## Tracking local integration

Integration is a **last-checked observation**, separate from review
attention, owner decisions and permission. The workspace list, detail
screen and `work situation STORE ID --json` expose it. A review can be
both `needs_review` and `committed`. The Blocked filter includes integration
discrepancies. Unknown or invalid observations never authorize work.

The Git adapter refreshes after preparation and after a commit attempt
that records a decision. The destination defaults to the active named
branch at that time. After external Git activity, or for an older
handoff, run this from the trusted checkout with the original private
preparation directory and the local branch receiving the change:

```sh
scripts/track-terminal "$store" effect-preview "$dir" feat/investigation-handoff
./satori work situation "$store" effect-preview --json
```

The tracker checks the original plan, corresponding runtime evidence,
receipts, Git objects and refs. It replaces the local observation under
STORE.integration/REVIEW_SHA.json. It does not change refs or use the
network. The terminal rereads this file; it does not poll Git.

- **prepared**: the expected single unstaged change remains in the
  detached worktree on the destination tip.
- **committed**: the exact verified commit is on the expected local
  branch but not in the named destination's history.
- **merged**: that exact commit is an ancestor of the destination,
  including a fast-forward. This is not a claim about remote publication
  or whether later commits reverted the change. Squash and cherry-pick
  are not inferred from similar content.
- **blocked** (exit 3): inspect the reported discrepancy, for example
  branch drift, incomplete receipts or invalid evidence. Do not replay
  an interrupted commit. If the review cannot be identified or refresh
  cannot write, the preceding observation may remain; check its timestamp.

## Assessing merge readiness

Use a trusted Git checkout with no concurrent writers. Check out the
intended destination first. Use the original preparation directory that
holds the local decision, completion receipt and staged plan:

```sh
scripts/merge-readiness "$store" effect-preview "$dir" feat/investigation-handoff
./satori work situation "$store" effect-preview --json
```

This is **not a merge command**. It refreshes local integration tracking,
then computes a proposed tree with Git's merge-tree. Git may write objects
to its object database. No checkout, branch, index, review decision or
provider session is changed. The adapter requires a clean destination,
the original base in its ancestry, unchanged target bytes and mode on
the destination, and exactly the reviewed single-file edit in the result.
Even a clean automatic combination of two edits to the target is refused.

The adapter compares every declared input to the corresponding Git blob
on both sides. It accepts only a matching terminal-linux-v3 runtime plan
with all candidate checks passing on every matching run. This covers
recipe inputs, not unlisted files or changes in the host toolchain.
An advance outside the inputs can reuse applicable evidence but always
produces a new destination assessment. A change to an input normally
requires another comparison, not a new model turn.

- **ready** (exit 0): inspect the exact commit, destination tip and proposed
  tree before deciding. This confers no permission to merge.
- **reverify**: resolve and run a fresh bounded comparison in a new empty
  directory, then repeat the assessment. Never reuse the spent run folder.
- **failed_checks**, **conflict**, **base_diverged**, **target_changed** or
  **checkout_changed**: inspect the blocker. Do not infer readiness from
  a prior pass. These findings and other non-ready observations exit 3.
  Errors such as an invalid review or concurrent change also stop the check.

The workspace displays a last-checked observation, not live Git status.
Readiness is suppressed after an owner history change, source drift, or
a different integration observation. Always reassess immediately before
acting; branch movement elsewhere is not automatically observed. Neither
review attention nor an earlier commit confirmation is merge approval.

### After a tracked merge

Run `scripts/track-terminal` after each destination change. Older merged
observations have no destination sample and need one refresh. The workspace
does not poll Git. Read three separate facts:

- `situation.health` compares the assignment source with its frozen base.
  It can stay current on a private snapshot or become stale in a working
  checkout. Neither says whether the change landed.
- `integration.state: merged` means the verified commit was in the named
  destination's history at the last observation. `integration.tip` pins
  that local commit. This is not a statement about publication.
- `integration.target_state` compares the committed file at that tip with
  the draft and original Git entries, not uncommitted working files.
  **exact** matches the draft. **changed** matches neither: the merge is
  historical, but continued behavior is unknown. Both show **completed**
  (exit 0). A partial revert with other edits may also look changed.
  **original** means the file returned to its old contents; **unavailable**
  means it is missing or no longer the expected regular file. These require
  inspection (exit 3) without discarding the merge record.

Merged reviews offer no new decisions, verification runs or revision
requests. Inspect recorded evidence or start a new assignment instead.

## Verify from the owner workspace

On Codeboy, use the installed release beside its trusted scripts and
recipe. Select the returned Codex review in `./satori workspace STORE`.
For current `src/terminal.blood` drafts press **T** to preview the change,
checks and limits. Inspect the whole edit. Only type `verify ID` for the
displayed review if you want the isolated comparison. A generic `yes`
does not grant it. Keep the window open for progress.

This uses the same one-use queue and capacity controls described below.
It checks the selected revision and decision history against the screen,
then rechecks the preview on confirmation. The foreground process can
only pick up that plan. A separate watcher can win the same claim;
refresh with **R** for the latest state. No second terminal is required.
Neither **Keep draft** nor sending a model turn implies permission to run
the comparison.

The review shows the recorded checks, or the queue state and what to
inspect if interrupted. Reopening does not re-run the check. For a ticket
left queued, use the existing watcher; never reissue a claimed plan.
**T** is not offered for a review with linked tickets, deferred or rejected
work, or tracked integration. Eligibility and runner checks may still
refuse an unsupported, already compared or changed plan. The original
command-line workflow remains available for other eligible plans.

## Automatic verification of reviewed drafts (Codeboy)

The automatic worker is opt-in. **Keep draft is not execution permission.**
Only an explicit queue confirmation authorizes one isolated before/after
comparison. Neither creating a job nor opening the workspace starts a worker.

Use a stable trusted checkout, the installed release and trusted local account
described above. Read the proposal and the selected tests before confirming.
From that checkout, start a bounded watcher in one terminal:

```sh
scripts/auto-verify watch "$store" 300
```

From another terminal, or before starting the watcher:

```sh
./satori work verification-plan "$store" "$id" examples/verification/terminal.json
scripts/auto-verify queue "$store" "$id"
# Inspect the quoted change, exact plan, limits and expiry, then type verify ID.
```

The watcher checks only explicitly queued tickets for this checkout. It waits
0–900 seconds for a ticket (0 = one scan), claims at most one, waits for
Codeboy's heavy slot, runs the same terminal-linux-v3 adapter and exits.
The wait limit governs pickup, not completion. No service is installed.
The 15-minute grant still gates each launch. No provider, checkout writes
or merge. Read the result in `work briefing` or `work verification-evidence`.

```sh
scripts/auto-verify status "$store" "$plan"
scripts/auto-verify cancel "$store" "$plan"
```

Use the full plan digest printed at queue time. Cancellation requests a stop
at the next gate; it does not kill a running side. A claimed ticket remains
spent on interruption, expiry, changed inputs, account limits or cancellation.
A recorded result can include failed checks (watcher exit 1). Status and
cancellation now print queue state first, then the same linked finding as
the briefing and a read-only evidence command. Match the full plan in the
output. The first line uses `finish_marker` instead of `recorded`: it is
not a verdict. If the result is missing or cannot be linked, inspect the
records; never delete claims to force a retry. Conversely, a recorded
comparison stands even if the watcher stopped before publishing its final
marker. The two reads are not atomic; refresh if a watcher is still active.

A `refused` result identifies a failed release or review check after
reservation but before handing off to the runner. Inspect the current
release or review before planning new work. An `unconfirmed` finding means the worker command returned but the watcher
could not confirm the result (for example, after a capacity timeout). It
does not establish whether the runner started. Missing refusal markers do
not prove execution or safety to retry. If `claimed_check_evidence` has
no matching result, inspect the private run directory in the ticket and
reconcile before acting. The manual route remains separate.

Blood checks a current, registered contained review with a complete change,
no deferral, rejection or integration observation, and no recorded comparison
of this exact plan. The queue binds the owner history as well as the existing
adapter grant (tools, plan, directory and expiry). Changes invalidate the
queued work. The worker checks before staging, before each side and before
publication. Local files in `STORE.verify-queue` are trusted owner records,
not authenticated messages. Don't edit them, run the manual route concurrently
or replace installed tools while a watcher is active.

For an opt-in native rehearsal on Codeboy, run
`python3 -B tests/auto_verify_native.py` **outside** the heavy lock.
It uses a disposable simulated provider and two competing watchers. The
winning watcher acquires the lock and runs two real isolated builds. The
test expects one recorded regression, no duplicate run and no owner action.

### Checking the queue from the briefing

Run `./satori work briefing "$store"` or add `--json` for each review's
`verification` list. This is a read-only snapshot, not a worker heartbeat.
`queued` means waiting for pickup, not that a watcher is running. A
`claimed` ticket can be waiting for capacity, running or interrupted;
do not retry it. `changed`, `expired` and `cancel_requested` report
observed conditions, not completed checks. The worker still checks the
full plan, history, resources and grant independently.

`candidate_passed` and `candidate_failed` describe the candidate in a
recorded comparison, not the current checkout, baseline, or owner decision.
A finished marker without matching evidence is `inspect`. New tickets
include the review revision. Older tickets are shown only when the exact
plan and grant match validated evidence for this review. An empty list
means no linked tickets. A null list indicates unavailable diagnostics
(for example, invalid files or more than 256 tickets). The briefing never
prints ticket paths or grants, or changes attention based on these signals.
