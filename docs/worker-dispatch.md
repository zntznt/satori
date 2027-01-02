# Increment 5: dispatch one assignment and collect one proposal

**5A–5C available locally; 5D offline adapter in progress.** In [4E](../experiments/acceptance/independent-worker.md)
a fresh coding session solved the task. The coordinator still copied the
source, explained the return format, launched the session and moved the
response. Remove that work without transferring the owner's authority.

## User outcome

One explicit delegation should end with **one reviewable diff or one
actionable blocker**. A fresh owner session can tell whether a worker ran,
what came back and what to do next. No chat transcript or manual file
copying required. Keep one source file, one Linux host and one private job per delegation.
Only the original Candidate task has a native worker and verification recipe. Implement in Blood.

Local CLI:

```sh
satori work prepare BASE ASSIGNMENT JOB MODE DEADLINE
satori work adapter-preview JOB codex
satori work dispatch JOB ADAPTER
satori work cancel JOB
satori work collect JOB
satori work dispatch-status JOB --json
```

MODE is manual or native; DEADLINE is an absolute Unix timestamp.
Manual jobs cannot use dispatch. Prepare and status never launch a worker. Dispatch is the only launch
point; on normal completion it calls the same collector as standalone
collect. Collect only recovers an already published return. Status is
read-only. Preserve all existing commands and record formats.

## Prepare and collect a manual job

Use the current Linux CLI with either an [owner-defined work order](work.md#define-a-manual-work-order)
or the [original Candidate assignment](work.md#exchange-a-worker-proposal). Use an owner-controlled local directory outside
the checkout. Keep the original base and job paths stable. One job is one
assignment, one mode, one deadline and a single admitted return.

```sh
umask 077
job=$(mktemp -d)
deadline=$(( $(date +%s) + 1800 ))
./satori work prepare "$base" "$assignment" "$job" manual "$deadline"
./satori work dispatch-status "$job" --json
```

Preparation is local. It assembles `delivery/source`, `delivery/assignment.json`
and `delivery/instructions.txt`. The owner-only `packet.json` is the
publication record. It lists relative file names, byte counts and SHA-256
digests. A missing or inconsistent record means stop, not permission to
use a partial directory. Repeat the same prepare command to check the
existing packet. Do not modify the delivery tree or work in place.

Inspect the contents for sensitive data before any approved transfer.
The allowlist limits **which files** are copied; it cannot detect secrets
inside source text. Give a separately approved worker only a copy of
`delivery/` and access to a trusted proposal packager. Do not share the
job, compiler credentials, owner inbox or ledger. No worker is launched
or authenticated. The manual launch label is always external and unobserved.

After receiving one regular JSON return, have the owner publish it as
`drop/return.json` in one local rename. For example, with a trusted
owner-side copy at `reply` and a single publisher:

```sh
test ! -e "$job/drop/return.json" &&
  cp "$reply" "$job/incoming" &&
  mv -n "$job/incoming" "$job/drop/return.json"
./satori work collect "$job" --json
./satori work dispatch-status "$job"
```

Collection must admit the proposal **before** the deadline (Unix seconds),
not just find a file with an earlier timestamp. Allow at most 1 MiB for the
return; reject linked files and extra entries. An invalid return stays in
the drop for inspection. Do not overwrite or retry it as a new proposal.
A durable admission stores the validated return. If interrupted, repeat
collect to finish importing those same bytes even after the deadline.
The normalized proposal alone goes into `inbox/`; the job holds admission
and collection records. A conflicting later file is an error, not a new
proposal. Preserve the job and original sources; this is not a sandbox.

### Use the terminal workspace

Start with a private directory as described below. This is a local,
line-oriented Blood interface; press Enter after each choice. No service,
provider login or model is needed.

```sh
store="$HOME/.satori-manual-workspace"
mkdir -m 700 "$store"    # once, only for a new workspace
./satori workspace "$store"
```

1. Use **+** to register an already collected manual job. Enter a short
   name and the absolute job directory. Check the path before typing
   `yes`. An existing workspace starts on its saved view (**P** to change).
2. Filter with **N** (needs review), **B** (blocked), **D** (deferred),
   **S** (answered) or **A** (all). Blocked includes invalid evidence
   and can overlap deferred. Enter a displayed number to open a situation.
3. Review the request, constraints and worker claim. **V** shows the full
   changed span, not just the CLI excerpt. Minus denotes frozen lines;
   plus denotes proposed lines. Matching outer lines are omitted, so there
   may be unchanged lines between edits. Long lines continue under the
   same number. **E** shows evidence identities. **F** checks references. **H** shows history,
   newest first. Enter continues a page; **B** returns.
4. Choose an eligible action by number. Supply a reason or note when
   prompted. Only `yes` at the preview records the action. Blank input
   cancels. No token copying, shell commands or worker launches are needed.
5. **R** refreshes. **B** from detail returns to the same filter. **Q**
   exits at a menu. EOF discards unfinished input, not earlier records.

The menu releases locks before prompting. A confirmation rechecks the
review, source health and owner history; if another session intervened,
check **H** and the refreshed situation before deciding again. For
automation use the text/JSON commands below, not menu numbers.

### Browse owner situations

Use a new, dedicated private directory outside all checkouts and jobs. Keep
its parent directories trusted. Use absolute paths without links, trailing
slashes or dot segments. Run these commands after collecting a custom manual
order, with `job` set to its absolute job directory:

```sh
store="$HOME/.satori-manual-workspace"
mkdir -m 700 "$store"    # first use only
./satori work register "$store" draft "$job"
./satori work situations "$store"
./satori work situation "$store" draft --json
```

All three commands support text and JSON. The owner picks a short ID such
as `draft`; the assignment's own label is not a unique review identity.
Registration pins the delivery and collection receipt. Repeating the same
registration is safe. A different job, review or ID cannot replace it.
The pilot accepts up to 64 collected custom orders; not pending returns,
native jobs or the original Candidate task. Keep the registry private:
its writers are trusted, not authenticated.

The list is ordered by ID. Detail includes the checked manual decision
below. Opening either view rechecks the evidence without modifying the job.
Health is independent of attention. Initial states before intervention:

| Health | Attention | What to do |
| --- | --- | --- |
| current | needs_review | Compare the full change with the order. |
| stale | resolve_blocker | Reissue against the new base or retire an obsolete hosted review. |
| unavailable | resolve_blocker | Restore access to the original checkout. |
| invalid | inspect | Check the job path, permissions and frozen evidence. No decision is shown. |

A successful list (exit 0) may contain blocked or invalid rows. Detail exits
0 for current, completed or retired reviews, 3 for unresolved checkout changes
and 2 for invalid or unknown reviews. A damaged
registry is an error, not an empty workspace. Use `situation.next` and
`situation.eligible` for the current owner view. The nested `decision`
preserves the underlying manual report, including its original guidance.

### Record an owner intervention

With a registered situation, preview the exact action first:

```sh
./satori work situation "$store" draft
reason='The report needs to distinguish claims from evidence.'
./satori work preview-intervention "$store" draft request_changes "$reason"
```

Read the effect, scope and resulting attention. Stop here to cancel; a preview
writes nothing. To confirm, substitute the displayed token below. In JSON
mode it is `receipt.token`. Use the same kind and input as the preview.

```sh
./satori work intervene "$store" draft request_changes "$reason" TOKEN
./satori work history "$store" draft
./satori work situations "$store"
```

All three new commands support `--json`. Supply one nonblank argument
(up to 1536 UTF-8 bytes without control characters) for a reason or note.
Avoid secrets: arguments may appear in shell history or process listings.

| Kind | Input | Local consequence |
| --- | --- | --- |
| `plan_scope_check` | FIRST:LAST | Plan a frozen-line comparison as the first receipt. No permission or execution. |
| `allow_scope_check` | Unix deadline | Allow one planned comparison on a future Keep draft. |
| `revoke_scope_check` | none | Permanently revoke that permission before disposition. |
| `keep_draft` | reason | Mark answered; trigger a separately permitted comparison if still eligible. This is not approval. |
| `request_changes` | reason | Mark answered and record a revision or blocker. Only an explicitly armed request permits a local turn. |
| `stop_revision` | none | [Revoke continuation](#stop-a-revision) for the exact pending revision. |
| `add_context` | note | Preserve context without changing attention or frozen evidence. |
| `supply_reference` | absolute file path | Pin a local reference without copying it or changing attention. |
| `retire` | reason | Permanently close one stale hosted review without declaring success. |
| `defer` | optional reason | Set attention to deferred. Health and blockers remain visible. |
| `resume` | optional reason | Restore attention using current health; do not restart a worker. |

**Retire review** is for obsolete work, not a temporary pause. In **Blocked**,
open the stale hosted review, choose **Retire review**, give the reason and
check the ID before confirming. The CLI uses the same preview and confirmation
above with kind `retire`. A deferred review must first be resumed. Unavailable
sources, manual reviews and reviews with integration records are not eligible.

The review remains in **All** and history, with its actual source health, prior
responses and evidence. It leaves **Blocked** without becoming completed.
There is no undo: restoring the old source does not reopen it. Use a new order
for future work. Retirement neither cancels running jobs nor retires related
reviews. The briefing keeps a group blocked while any member is blocked and
lists fully retired groups separately. Later tracking discrepancies still surface.

Only a current, unanswered review can receive a disposition. An answered
review can still receive notes and references. Historical reviews allow deferral; deferred reviews allow resumption.
Both also allow revoking pending permission. Invalid evidence permits no new
action. A changed checkout takes precedence over a previous disposition.
No action here authorizes running code, merging, spending or contacting a worker.

The owner workspace serializes confirmations and rechecks the job under
its lock. A changed review, health, input or intervening receipt requires a
fresh preview. Repeating the exact confirmed request returns the original
receipt as `already_recorded`, not a new effect. A token is not a credential.

History is ordered, local to the registered review and append-only through
this CLI. Keep `.history` with the registry. The pilot supports 128 receipts
per review, reserving room to resume and answer if needed.
Replay validates the chain and rejects gaps or altered records;
it cannot detect a trusted writer removing a suffix or rewriting the entire
store. After interruption, inspect history and retry the same confirmation
rather than editing files. Historical receipts describe what was recorded,
not whether the checkout is still current.

### Bind a revision policy

A [reusable policy template](../examples/work/revision-local.json) specifies
a capability, ordered attempt slots and the exact actions allowed. The first
capability is `filter-en-v1`, limited to the empty-filter message. Its actions
are draft, check and return for private review. A single slot may select either
pinned local Qwen model. Two slots must be 0.5B then 1.5B, with the second
reserved for a completed wording failure, never a timeout or missing response.
No hosted provider, command, runtime path, arbitrary action, merge, or paid
fallback is accepted. New capabilities require trusted application support.

For an unanswered, current review, preview and inspect the complete receipt:

```sh
policy="$PWD/examples/work/revision-local.json"
end=$(( $(date +%s) + 1800 ))
./satori work revision-policy "$store" draft "$policy" "$end" --json
```

The absolute Unix deadline must be in the future by at most 24 hours. Use
the same deadline and the returned `receipt.token` after checking the policy,
workspace identity, review, revision and history. A preview writes nothing.
A confirmed binding freezes the interpreted policy, not the file path.

```sh
./satori work revision-policy "$store" draft "$policy" "$end" TOKEN --json
./satori work revision-policy "$store" draft --json
# Permanently cancel the binding, even if the job is no longer readable:
./satori work revision-policy "$store" draft revoke TOKEN --json
```

The status command is read-only. Missing bindings are `unbound`. A
`bound` policy is a set of limits, **not a dispatch grant**. Revocation
is permanent. Version 1 does not support replacement or renewal.

### Queue a revision

1. [Bind a policy](#bind-a-revision-policy) **before** answering a current
   review. The binding alone does not queue work.
2. Choose **Request changes**. Check the feedback, ordered local models,
   maximum attempts and deadline in the preview. Only confirm if it says
   **Queue one revision**. The CLI uses the same [preview and confirmation](#record-an-owner-intervention).
   A binding or history change between these steps invalidates the preview.
3. Reopen the workspace, or inspect the work separately from the decision:

```sh
./satori work briefing "$store"  # optional --json
./satori work situations "$store" --json
./satori work situation "$store" draft --json
./satori work revision-brief "$store" draft --json
```

The read-only briefing groups registered reviews by verified hosted revision
links, not by file, name or objective. It lists blocked groups first, then
decisions, other work, completed groups and retired groups. Each review retains its own
status and next step. Missing or invalid parents stay separate. Historical
checks are not current approval; grouping never transfers a decision.
Unregistered jobs are outside this report (use J in the workspace).

**Answered** means the owner responded. Read `situation.progress` for
the work status. A queued revision has `status: revision_pending`,
zero attempts used, the frozen limit and an assignment ID matching
`revision-brief`. Queueing by itself grants no dispatch. To allow one local turn,
[arm the controller](#run-the-headless-controller) before the decision. The separate local pilot cannot
consume a queued assignment. The scope check for Keep draft is independent.

If the preview says no work will queue, cancel to fix the policy or feedback
first. Confirming anyway records the feedback with a blocker, not a future
grant. Filter feedback is limited to 256 bytes and cannot include the
model control prefix. The **Blocked** filter includes revision blockers
even for current checkouts. A later revocation, deadline or source change
can block an existing assignment without erasing its identity. Missing or
damaged evidence is not permission to proceed.

The v2 request receipt stores the policy snapshot or blocker alongside
the feedback. Its token identifies one revision of the frozen parent job.
There is no second queue write: list, detail and restart reconstruct the
same assignment. Notes, repeated confirmations and refreshing do not create
new work. Older v1 requests remain manual, with no progress record. A
previously recorded request cannot be enrolled by adding a policy later.

### Run the headless controller

The default arm below permits the **first local turn only** for one review.
No daemon is installed. Use a trusted private copy of the pinned runtime
for the policy's first model (see [local wording pilot](#local-wording-pilot)).
The process uses the same native trust boundary and offline restrictions.
Do not accept runtime directories from a job, a model or a shared writable
location. Use the host resource guard. The command below is illustrative;
on Codeboy run the controller under `~/.local/bin/heavy` with disk-backed
temporary storage. Waiting occupies that slot too, so keep the wait short.

Before answering a review, bind a policy, then separately preview and
confirm permission for one controller turn. Use the **arm token** from
the first command, not the policy token. The latter is for revocation.

```sh
./satori work arm-controller "$store" draft --json
./satori work arm-controller "$store" draft ARM_TOKEN --json
```

Start the controller in a separate process, independent terminal or
supervisor. It waits up to the specified number of seconds (0–300)
for an eligible request; 0 checks once. The wait is for a request, not
a limit on total startup or inference time. An idle exit spends no attempt.
Closing the owner workspace does not stop an independently hosted process;
closing the controller's own terminal may stop it.

```sh
./satori work controller "$store" draft "$runtime" 30 --json
```

In the owner workspace, preview **Request changes**. Confirm only if
the preview explicitly permits one headless local turn. Arming invalidates
a previous queue-only preview. It never upgrades existing decisions.
Without a matching receipt (v3 for response only, v4 for evaluated return, v5 for conditional correction) and the matching arm and policy, the controller cannot
launch. Revoking the policy also blocks the controller. A turn already
reserved may still run; revocation before settlement withholds its output.
Use [Stop revision](#stop-a-revision) to revoke further work, not to kill a process.

- The model hash is checked outside the workspace lock. The controller
  reacquires it, validates the current job, active authority and request
  again, and requires more than 61 seconds until expiry for a 60-second
  worker. It reserves a private attempt before releasing the workspace.
- The owner can inspect `work situations` during inference. A separate
  directory lock distinguishes a live reservation from a lost controller.
  A spent or ambiguous slot never launches again. A host restart does not
  resume an interrupted attempt or restart the controller automatically.
- With `arm-controller`, a valid process result becomes `response_ready`, **not** a proposal or
  acceptance. The raw answer is private, stored under
  `.history/.turn-REQUEST/response.json` with its digest in `result.json`.
  No source changes, collection, retry, network fallback or merge occur.
  Progress is authoritative for this turn. The ordinary review's
  `authorized` and `runnable` fields are not a controller grant.
- Exit 0 means idle or response saved; 2 indicates refusal or an I/O
  problem; 3 means failed or withheld. On uncertainty inspect the workspace
  before doing anything else. Never clear a reservation to retry.

Offline guards: `python3 -B tests/controller.py`. The optional
`python3 -B tests/live_controller.py --run-one-local-turn RUNTIME`
runs a real 1.5B turn in a disposable workspace using a separate operator
session and no hosted provider. It also checks duplicate prevention,
evidence integrity and unchanged source.

### Inspect controller progress

Open the owner workspace and refresh with **R**, or use
`work situation STORE ID --json`. This is a snapshot, not a live feed.
Use **B** to find interrupted turns and pending work that needs an operator.

- `attention` describes the original owner decision. It stays `answered`
  even when the revision needs intervention.
- `progress.status` describes durable work. For example, a missing second
  runtime leaves `correction_pending`, with one of two attempts spent.
- `execution` describes an armed local controller. Its `controller` field
  reports waiting, active, interrupted, stopped or unknown. A nonblocking
  lock check on the immutable arm distinguishes a live process from old
  activity. Only one controller can wait on the same review. A lock proves
  attachment, not model health or forward progress.
- `execution.phase`, `model`, `attempt` and `remaining` describe the current
  or next slot (last slot on completion). Remaining is an upper bound, not
  permission to retry. `last_activity_unix` is the last recorded event or turn
  completion, zero when unknown. The terminal shows its age on refresh.
- `execution.attention: intervention_required` puts the row under **Blocked**.
  For `runtime_unverified`, check the indicated trusted runtime and its
  pinned files. Restart with the same grant and both paths for a correction.
  An interrupted **reserved** slot is spent; do not clear it to retry.

The private `.history/.activity-ID.json` snapshot is replaced on transitions,
not on every poll. It records no paths, prompts, or raw errors. Old or
invalid diagnostics cannot authorize a turn or override the checked result.
Reading progress never launches work. There is no automatic restart.
Offline process checks: `python3 -B tests/activity.py`.

### Stop a revision

Open the **original** review (often under **Answered** or **Blocked**).
Choose **Stop revision**. Check the stage and number of attempts already
spent. Type `yes` to revoke permission permanently, or anything else to
leave it unchanged. **R** refreshes the status. **H** shows the stop receipt
separately from the original review decisions.

The action is available for a current queued revision, an active turn,
a pending correction or a saved response awaiting automatic collection.
It is not an undo for an already delivered review. To revoke a policy before
there is a request, or if the job cannot be read, use
[policy revocation](#bind-a-revision-policy) instead.

```sh
./satori work preview-intervention "$store" draft stop_revision --json
# Confirm only after checking receipt.action; use receipt.token below.
./satori work intervene "$store" draft stop_revision STOP_TOKEN --json
./satori work situation "$store" draft --json
```

- **Stop requested** (`stop_requested`): permission is already revoked,
  but the controller or reserved worker may still be finishing. Satori
  does not send a kill signal. A reserved attempt stays spent and its
  new output is withheld.
- **Stopped** (`stopped`): no further dispatch, correction or publication
  is permitted. Earlier evidence remains private. Restarting the controller
  or resuming a deferred review does not restore the grant.
- If work advances between preview and confirmation, refresh and preview
  again. Confirmation and publication share the workspace lock. If
  publication wins, the child review remains intact. If stop wins, there
  is no child. Repeating the same confirmed token is idempotent.

The stop receipt in `situation.progress.stop` is also the durable policy
revocation marker. This single write avoids a gap between recording the
decision and enforcing it. It uses no slot in the numbered `work history`
journal. Earlier token-only revocations remain valid and distinct.
Offline tests: `python3 -B tests/stop_revision.py`.

### Live stop and recovery

Codeboy Linux, 2026-12-30, release at `82d0f10`. Two disposable reviews,
three native turns total, scripted owner input. No change to the runtime.

- **First draft, one turn: inconclusive overlap.** The 0.5B worker's result
  was withheld. By the time the first observer checked after terminal exit
  it could no longer identify that process. This is not a live overlap pass.
- **Recovery and stop, two turns: passed.** The first answer omitted the
  shortcut. With no second runtime, **Blocked** named the unverified 1.5B
  model. The owner saw one spent slot and one remaining. The next controller
  was given only a working second runtime. It entered correction, bound to
  the original assessment. All first-turn records stayed byte-identical.
- **Stop during correction:** the revised observer sampled the controller's
  descendant process concurrently with terminal confirmation. It matched
  the runner executable, PID and start time, and the expected mapped model.
  CPU time increased both before confirmation and after the revocation
  marker appeared (observed intervals: 0.31 s and 0.06 s of CPU). This
  establishes live worker overlap, not a particular token-generation phase.
- **Settlement:** the menu showed **Stop requested**, then a fresh process
  reported **Stopped** with both attempts spent. Only the correction claim
  and withheld result remained in the second slot. No correction response
  or child review appeared. Restart was refused and duplicate confirmation
  produced the same receipt without changing the workspace. No source edit
  was applied. The publication race was tested offline, not forced live.

Reproduction requires Linux process visibility for this controller's own
children, the pinned private runtimes, disk-backed temporary storage and
the same host guard as above. Use separate grants for the two commands.
The first command uses the revised observer, not the original late sample.
Exit 4 means inconclusive; it does not refund a turn.

```sh
python3 -B tests/live_stop.py --run-one-local-turn "$small_runtime"
python3 -B tests/live_stop.py --recover-and-stop-two-turns "$large_runtime" "$small_runtime"
```

These trials do not test forced process termination, host reboot or human
comprehension. See [the earlier non-cancelled handoff](#live-correction-and-recovery)
for the normal path to a draft or exhausted correction.

### Return a checked draft

On an unanswered, policy-bound review, use **instead of** `arm-controller`:

```sh
./satori work arm-review "$store" draft --json
./satori work arm-review "$store" draft ARM_TOKEN --json
./satori work controller "$store" draft "$runtime" 30 --json
```

Use the same trusted runtime and host guard as above. In the other
terminal, confirm **Request changes** only if its preview explicitly
mentions automatic evaluation and registration. The grants cannot replace
each other. This permits one turn even with a two-model policy. No prior
decision or saved v3 response becomes eligible.

The controller reads the completed turn, verifies the response digest and
checks the English empty-filter wording against the source and prior draft.
`filter-en-v1` checks a narrow wording pattern, not general clarity or the
truth of a worker's claims. It reconstructs just the allowed line. The
evaluation in `.history/.turn-REQUEST/evaluation.json` binds the result,
assignment, parent revision and proposal. Never edit these private files.

- **Published** (exit 0): open `rev-REQUEST` under **Needs review**.
  The new review has a frozen base and its own history, no inherited
  permissions. The original remains answered. Neither approval nor source
  edits are implied. Revocation does not erase an already published draft.
- **Blocked** (exit 3): inspect the parent under **Blocked** for the failed
  criterion or capacity limit. A correctable verdict does not grant a retry.
- **Interrupted**: if the parent says `response_ready`, repeat the same
  controller command with wait 0 before expiry. It resumes collection, not
  inference. A spent claim without a completed result cannot resume.
  Invalid evidence, conflicts or refusal (exit 2) require inspection; never
  clear a claim. There is no automatic supervisor.

Offline: `python3 -B tests/collection.py` exercises saved-turn recovery,
concurrent publication, owner decisions and failure paths without inference.

### Allow one conditional correction

Choose this **instead of** the other two arms, before answering a fresh
review. Bind the two-slot policy from `examples/work/revision-local.json`.
Policy alone never grants a second turn. Preview and confirm the exact
**arm token**, then run the independent controller with **both** dedicated
trusted local runtimes (same resource guard and trust boundary as above):

```sh
./satori work arm-correction "$store" draft --json
./satori work arm-correction "$store" draft ARM_TOKEN --json
./satori work controller "$store" draft "$small_runtime" 30 "$large_runtime" --json
```

In the owner workspace, **Request changes** must explicitly show the two
local models, deadline, and conditional handoff before confirmation.
Existing v3/v4 decisions do not upgrade. No paid fallback or daemon.

1. Qwen 0.5B drafts. A passing answer publishes directly; no second launch.
2. Only a completed `filter-en-v1` miss (unchanged text, missing explanation,
   instruction, A key or restore action) can enter `correction_pending`.
   Satori rechecks the request, policy, first result, feedback, workspace
   capacity, source, remaining time and 1.5B runtime. A missing or invalid
   runtime refuses launch without spending that slot. Restore the trusted
   runtime and resume the same controller command with wait 0. Allow more
   than 61 seconds remaining for **each** turn.
3. Qwen 1.5B receives the original wording task, first answer as data and
   criterion-specific feedback. Its reservation in
   `.history/.turn-REQUEST/correction/claim.json` binds the first evaluation.
   The same evaluator checks the new response. Only one review can be
   registered. No permission transfers to that review.
4. A second miss stops under **Blocked** with advice. Invalid format,
   process failure, interruption without a completed result, changed
   evidence, revocation or an expired policy never trigger another model.
   Inspect progress before resuming. Never remove a reservation.

Offline: `python3 -B tests/correction.py` exercises saved responses and
claims without invoking inference. This does not qualify either model.

### Live correction and recovery

Two scripted owner sessions on Codeboy tested the release at `ce944d5`
on 2026-12-30. Each used a disposable checkout and private workspace,
one controller at a time, and the pinned Qwen 0.5B then 1.5B runtimes.
The owner terminal confirmed **Request changes** and exited. No generated
code was executed, applied or merged.

| Trial | First result | Correction | Reopened workspace |
| --- | --- | --- | --- |
| Continuous, “Needs to be clearer” | Missing A instruction | “A filter hides all reviews. Press A to show all reviews.” | One linked draft under **Needs review**, with diff and evidence |
| Restart, “Tell me why the list is empty and how to get my reviews back” | Echoed instructions instead of giving the requested action | Repeated the draft the owner had already rejected | **Blocked**: unchanged; two attempts used, no third turn |

The recovery run deliberately supplied an unavailable second runtime.
The controller refused it before reserving attempt two. A new controller
with **only** the second runtime available resumed the same request.
The first attempt's files were byte-identical afterwards. The operator saw
the runtime error, but the owner view at that revision only said
`correction_pending`. E.1 now surfaces the refusal separately.
A pending slot is not evidence that a controller is running.

For the published review the harness also simulated the instant before the
registration rename by moving only the disposable registration back to its
staging name. With neither runtime available, replay restored the identical
registration and situation list. Both trials refused duplicate dispatch
without changing workspace records. This was not a host crash, automatic
service restart, human usability test or general assessment of model quality.

To repeat, use the same host resource guard and private disk-backed temporary
storage as above. Each command opts into up to two real local turns. The
harness checks the handoff and resulting state, not exact model wording.
Inspect the reported status: a valid blocker is not a successful revision.

```sh
python3 -B tests/live_correction.py --run-up-to-two-local-turns "$small_runtime" "$large_runtime"
python3 -B tests/live_correction.py --run-up-to-two-local-turns --recover-between-turns "$small_runtime" "$large_runtime"
```

### Pull a requested revision

Run `./satori work revision-brief STORE ID --json` locally after a
**Request changes** decision on a current manual review. This read-only
command returns the previous changed span, owner feedback, parent review
and proposal fingerprints, request token and a new manual assignment.
The assignment ID binds the request token, not any later note. It keeps
the original base, file, objective, constraints and acceptance criteria.
The command rejects stale, deferred, invalid or unrequested work.

The brief is private: it contains source and feedback. It does not include
other notes, pinned paths or the workspace location. Inspect it before
sharing. Keep the entire brief with the assignment: extracting only the
`assignment` field loses the feedback and previous change. Use that field
for a fresh manual job against the original checkout, and return the new
proposal through the usual collection workflow. Register under a new
review ID. The previous decision remains historical.

This is a pull handoff, **not** a background worker. It grants no permission,
sends nothing and does not prevent two callers from reading the same brief.
Production Codex dispatch is still blocked; do not use the offline driver
or a manual receipt as evidence of a live launch.

### Local wording pilot

One explicitly selected local inference route exists for the single
empty-filter line in `src/terminal.blood`. It is not a general coding
adapter, an automatic consequence of Request changes or a fallback from
Codex. A revision request is data, not permission. Only invoke this command
as the owner when deliberately spending the one local attempt:

```sh
./satori work local-copy STORE ID REQUEST TRUSTED_RUNTIME --json
```

Use the full request digest from a fresh revision brief. Inspect the
objective and draft first. The narrow prompt supplies the previous
message and short feedback with fixed instructions about the filter
and A key. It does not infer arbitrary constraints from the order.
No manual collection, publication, or code execution is implied by a
successful return. Standard output contains the complete private proposal.

**Linux only.** Use the [verified local runtime](../experiments/local-trial/README.md)
in a private owner-controlled directory, separate from the job and workspace.
The controller checks the pinned weights and executable, not dynamically
loaded libraries. Trust the entire installation. This is a trusted native
process, not filesystem isolation. Never select a path from worker content.
Use the host resource guard. The pilot uses one CPU thread, a 60-second
inference deadline, a minimal environment, offline mode and the existing
socket/connect/io_uring_setup denial. No tools, account or cloud route.
The workspace is locked during this short synchronous experiment.

A reservation under `.history/.local-copy-REQUEST` precedes inference.
An existing directory blocks reuse even after interruption. A successful
process leaves its raw response there; the controller accepts bounded
plain text, reconstructs a single exact line and rechecks source freshness
before writing a proposal. The model cannot supply paths or program syntax.
Format acceptance is **not** semantic acceptance. Review against the order.
The first real local run produced two sentences but omitted the required
A key. The proposal passed structural collection and failed human criteria.
No automatic retries or provider changes.

#### Wording checks and one explicit correction

For the filter pilot only, `filter-en-v1` checks for filter/review wording
in the explanation and an instruction beginning with **Press A to** or
**Hit A to** followed by a recognized recovery action. This English
pattern check can reject useful alternatives and miss misleading prose.
It is not a general evaluator. Passing means ready for human judgment,
not acceptance. Failure retains the response and a linked check rather
than publishing a new proposal. Older 0.5B proposals are checked on read
against their recorded response; the original is never removed.

- `work local-copy` selects the original 0.5B model. Use
  `work local-copy-large` with the same arguments to select the
  [1.5B Q4_K_M weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf)
  in a separate runtime using the same verified runner. They share one
  initial slot, so changing model does not reset the budget.
- `work copy-status STORE ID --json` inspects the current request and
  complete evidence without launching anything. A nonempty `retry_token`
  previews one specific correction for a failed 0.5B check. The token is
  not authorization or a secret.
- The owner's explicit `work retry-copy STORE ID TOKEN TRUSTED_LARGE_RUNTIME --json`
  authorizes one 1.5B turn with the failure reason and correction guidance.
  A durable continuation directory consumes that slot before inference.
  No provider fallback, automatic launch or third attempt. Stale, incomplete
  or inconsistent records stop the operation. Reviewable answers cannot retry.

As before, choose a trusted native runtime and use the host's resource
guard. The opt-in `tests/qualify_copy.py --run-four-local-turns SMALL LARGE`
compares two matched prompts on disposable jobs, without owner records.
Use Python to run this test harness, not the Blood application itself.

### Complete owner loop

For a fresh, collected manual review, use **V** to find the original
line numbers. Decide which original lines may change independently of
what the worker happened to edit. Choose **Plan scope check** as the first
recorded action and confirm the inclusive range. Optionally **Allow one
scope check** before deciding. This is a separate, expiring permission.
You can quit and reopen between these steps.

Review the draft on its merits. **Keep draft** triggers the comparison
only if the plan and permission still apply. **Request changes** closes
the permission without running a check. Neither sends a message or merges.
Quit and reopen the same workspace. **Answered** means you responded,
not that the comparison passed. Inspect **E** for the finding and **H**
for the reason you gave. If interrupted, preserve the evidence and do not
repeat the decision as a way to restart work.

The offline regression suite `python3 -B tests/owner_loop.py` uses the
built executable and disposable local jobs. It exercises registration,
planning, permission, review and recovery across separate terminal
processes, including mismatch, revocation, revision request, checkout
drift and simulated missing-result recovery. Only the fault-injection
test removes a result from a disposable job. This validates one local
follow-up, not unattended scheduling, worker delivery or code correctness.

### Plan a scope check

On a fresh, current manual review choose **Plan scope check** before
recording anything else. Enter the allowed range of lines in the original
file, for example `12:18` (one-based, inclusive, no spaces). Both endpoints
must exist. Review the preview and confirm. Alternatively:

```sh
./satori work preview-intervention "$store" draft plan_scope_check 12:18
./satori work intervene "$store" draft plan_scope_check 12:18 TOKEN
# Optional read-only inspection; not a trigger:
./satori work eligibility "$store" draft --json
```

Use the returned preview token, not a digest from the worker. The plan
is the first receipt, bound to the exact review and the fixed
`frozen-line-scope-v1` recipe. It cannot be added after a decision, note,
reference or deferral. An older decision preview cannot be confirmed
after the plan changes the history. A new plan requires a fresh review.

| Situation | Eligibility status |
| --- | --- |
| No prior plan, even if the owner kept the draft | `unplanned` |
| Plan, no disposition (notes and references do not count) | `awaiting_decision` |
| Deferred | `deferred` until resumed and rechecked |
| Revisions requested | `revision_requested` |
| Kept draft with a matching plan and current base | `decision_met` |
| Planned but the base changed or is unavailable | `blocked` |

The read-only report distinguishes the plan receipt, disposition receipt
and latest history token. A later note does not become a second decision.
Only `decision_met` sets `decision_eligible`; `authorized` and `runnable`
remain false. Exit 0 means a current report, not approval. Historical
reports exit 3; invalid evidence or history exits 2 without a decision.

### Authorize one comparison

After planning, choose **Allow one scope check** and enter 1–60 minutes.
Confirm the exact deadline. For the CLI use the same absolute Unix time
in seconds for preview and confirmation, in the future by at most one hour:

```sh
until_s=$(( $(date +%s) + 600 ))
./satori work preview-intervention "$store" draft allow_scope_check "$until_s"
./satori work intervene "$store" draft allow_scope_check "$until_s" TOKEN
```

Permission is optional. Revoke it before answering with **Revoke scope
check**. No renewal, retroactive permission, or transfer to another review.
Only a fresh **Keep draft** can trigger the operation. Deferring does not
pause the clock. Requesting changes closes unused permission.

Satori locks the workspace and job, records the decision, revalidates the
review and reserves one attempt under `.history/.scope-ID/`. It checks the
frozen inputs, current base and deadline again before comparing in memory.
The replacement must preserve the exact prefix and suffix outside the
range without overlap. Lines end at LF or EOF; a protected suffix must
still start on a line boundary. The edited region may grow or disappear.
A pass says nothing about correctness. No proposed code is executed.

Read `permission`, `expires_unix`, `grant` and `outcome` separately from
decision eligibility. A missing claim means no attempt (`not_run`); a
claim without a validly published result after interruption is
`interrupted`. Malformed records fail validation. Neither recovery nor
retry executes the check. A result (`pass` or `mismatch`) is bound to the
recipe, review, plan, grant and decision under the private-store trust model.

### Inspect comparison evidence

Open **E** on the review or run
`./satori work eligibility "$store" draft --json`. Read `health` first:
a stale or unavailable checkout makes a result historical, not evidence
for the new checkout. The decision, plan and grant identify the trigger.
The `evidence` object describes the attempt, not the worker's claim.

| Durable records | Evidence phase | Interpretation |
| --- | --- | --- |
| Neither claim nor result | `not_started` | No reserved attempt. Reopening a decision cannot start one. |
| Valid claim only | `interrupted` | Attempt spent. No verified finding. Preserve the files; no automatic retry. |
| Valid claim and linked result | `completed` | Inspect `outcome` and `evidence.reason`. |
| Invalid or unlinked records | No trusted report | Eligibility exits 2. The list marks this review invalid. Inspect owner history; do not retry. |

New claims identify the review, recipe, plan, grant, decision, file, range
and SHA-256 digests of the frozen original and proposal JSON. Each result
references the exact claim and checksums the reason. This detects accidental
corruption, not deliberate rewriting by someone who controls the private
store. Evidence contains no source excerpts.

`outside_preserved` means the scope check passed. A mismatch identifies
the first failed condition: `overlap` (too short for both protected regions),
`prefix` (before the allowed lines), `suffix` (after them), or `boundary`
(the suffix is joined to a preceding line). This is not an exact edit
location or a correctness test. Use **V** for the full change.
Older claims and results are read as `legacy` without inventing a mismatch
location. Reading, reopening and retrying confirmations never run the
comparison to fill gaps or rewrite old evidence.

### Automatic reevaluation

When a review has a plan, confirming an intervention now returns both the
saved receipt and the current follow-up. The list and detail views show
that same result without requiring a second command. For example, after
**Keep draft**, owner attention is **answered** while the follow-up is
**decision met**. Without prior permission no check runs.

- In JSON, planned confirmations and exact retries include `followup`.
  `work situations` exposes it on the row; `work situation` exposes it
  under `situation.followup`. Absent or null means there is no validated
  follow-up to present. Check health before interpreting an empty result.
- The saved receipt is the recovery point. There is no separate status
  file, queue or watcher. On refresh or restart, Satori validates the job,
  replays the owner receipts and rechecks the source and frozen line range.
  If the checkout changed, the earlier decision remains historical and
  the follow-up is blocked.
- After a lost reply, retry the exact confirmation. An `already_recorded`
  reply identifies the original receipt, but its follow-up reflects the
  latest history and current source, not the original response. A successful
  confirmation acknowledges storage, not eligibility. If Satori reports
  that the receipt was recorded but the follow-up is unavailable, inspect
  history and evidence rather than issuing a new decision.

### Reference files and opening view

**One review.** Choose **Supply reference** from the numbered actions
on a current review. Enter the absolute path to a trusted, regular local
file up to 8 MiB. Use a stable path without symlinks, hard links or dot
segments. The path has the same 1536-byte text limit as notes. Check the
path and SHA-256 digest before confirming. If the bytes change between
preview and confirmation, preview again.

```sh
./satori work preview-intervention "$store" draft supply_reference "$file"
./satori work intervene "$store" draft supply_reference "$file" TOKEN
./satori work references "$store" draft --json
```

**F** (references) checks the saved pins on demand. `unchanged` means
matching bytes, not scientific validity or approval. `changed` means a
different digest. `unavailable` includes missing, unreadable, oversized
or linked files. Historical receipts still replay without the file. The
private receipt holds the path and digest, never the file bytes. Nothing
is added to a job, shared with a worker or treated as verified evidence.
Use trusted local paths; this does not sandbox other same-account processes.

**One workspace.** Choose **P** in the list, preview an opening filter,
then confirm. This affects the next session, not the current filter.
**Reset** restores the built-in **All** view. The CLI accepts `All`,
`Needs review`, `Blocked`, `Deferred`, `Answered` or `Reset`.

```sh
./satori work preference "$store" --json
./satori work preference "$store" "Needs review"
./satori work preference "$store" "Needs review" TOKEN
```

The first command reports the effective filter, source and preference
history. Replace TOKEN with the preview token only after checking the
effect. Preferences have their own receipt chain under `.history/.preferences`,
bound to the absolute store path. Keep that path stable. This pilot allows
128 preference records, reserving the final one for reset. Neither setting
a filter nor resetting it changes any review, worker policy or permission.

### Read a manual decision view

For an owner-defined assignment, `work collect JOB` and a fresh
`work dispatch-status JOB` show the same decision view on a current base.
Only collection can admit a return. The view needs no conversation, worker
connection or original work-order file. Add `--json` for structured output.

- Read the objective, constraints and acceptance criteria from the frozen
  assignment. `unverified_evidence` is the worker's declaration, not a
  finding. The CLI checks packet and proposal integrity, not correctness.
  A manual launch is unobserved and usage is unknown.
- `review` identifies the original base, candidate and proposal digests.
  The existing first-difference `preview` is retained. `change` trims common
  leading and trailing lines and shows the intervening region against the
  frozen file, including any unchanged lines between edits. Each side is
  limited to 4096 UTF-8 bytes. Check `truncated` before relying on it.
  Text additionally shows at most 24 quoted lines per side, marked
  when shortened. The next action precedes the code, not inside it.
- Read the **top-level** status and `base_state` first. If the checkout
  changes or disappears after collection, status returns `blocked` (exit 3)
  with `stale` or `unavailable`. The nested review is historical, not an
  approval. Restore access or reissue against the new base. No stale
  collection is permitted. Corrupt frozen evidence is an error, not a
  historical review.
- Neither the decision view nor a retained proposal grants permission
  to execute or merge. The original Candidate and native fixture reports
  retain their prior format.

On success, inspect the complete change, not just the bounded preview:

```sh
jq -j .replacement "$job/inbox/proposal.json" > "$job/review.blood"
target=$(jq -r .file "$job/delivery/assignment.json")  # checked frozen assignment
diff -u "$job/delivery/source/$target" "$job/review.blood"
```

A diff exit code of 1 indicates differences. Store the reviewed digest
from `review.proposal` independently. The review records collection only:
`authorized` and `verified` are false at import, not a live verification
status. Custom orders stop here. For the original Candidate task only,
continue separately with [owner authorization](work.md#authorize-a-reviewed-proposal)
using the original base and assignment and this job's inbox. No automatic
build, execution, verification, merge or provider call.

Exit 0 means prepared or collected for review. Exit 3 means pending,
delivered but unchecked, expired, interrupted or blocked. Exit 2 means
invalid input, conflict or I/O failure. Status is read-only. Native jobs
require a matching supervisor completion before accepting any return.

## Dispatch the local fixture

Use an older trusted Satori snapshot that lacks the Candidate line and
still has the original Next line in its formatter. The fixture performs
one hard-coded edit. It is not an AI session, and will refuse a source
that already contains that edit. Use a new private job on local Linux
storage, outside the source tree:

```sh
umask 077
job=$(mktemp -d)
./satori work prepare "$base" "$assignment" "$job" native "$(( $(date +%s) + 600 ))"
./satori work dispatch "$job" fixture-v1 --json
./satori work dispatch-status "$job"
```

The foreground supervisor reserves the only launch in `launch.json`
before spawning the same trusted executable as a child with an empty
environment, a fixed argument list and the delivery directory as its
working directory. It never runs the returned code. Do not substitute
an untrusted binary: this is **not** a sandbox. The fixed worker reads
the packet and a cancellation flag, and returns bounded JSON on stdout.
No packet-supplied commands, credentials or model calls are involved.

The supervisor releases the job lock during execution and holds a separate
lock on the claim. Another caller can inspect status or request a stop
with `work cancel JOB`. Cancellation before launch prevents it. During
execution it is cooperative: the slow worker polls the flag and the
supervisor rejects output if cancellation wins the lock before completion.
It does not undo completed work. A supervisor crash may leave the bounded
fixture finishing independently; a reservation without a live supervisor
or completion means `reconcile`, never relaunch. Do not delete the claim.

`completion.json` records the claim digest, outcome, elapsed time, bounded
diagnostic and output digest on success. A return must match the completed
launch, packet and deadline. A normal dispatch calls the same collector as
`work collect JOB`. After an interruption, collect can finish a trusted
completion; without one, a file in the drop is not sufficient. Review the
full replacement as above. Only a separate owner authorization can permit
verification.

For tests only, fixed adapter names `fixture-fail`, `fixture-empty`,
`fixture-slow` and `fixture-timeout` exercise nonzero exit, missing output,
a short cooperative delay and timeout. The timeout case has a 200 ms cap;
the other cases have a five-second cap. Each consumes a separate job.
The job deadline limits acceptance, not immediate process termination.
No fixture is a provider adapter.

## Preview the coding adapter

**5D.1 and the offline protocol portion of 5D.2.** The production CLI
does not start Codex for a coding assignment. Use a fresh, unspent
native job from above, before dispatching any fixture:

```sh
./satori work adapter-preview "$job" codex --json
```

Preview checks the delivery inventory and current base. It reports the
assignment payload's byte count and digest, the selected file digest and
the two instruction strings. It does not print the source. The payload
is the canonical assignment plus the UTF-8 contents of src/satori.blood
(up to 64 KiB). No checkout path, other source files, tools, credentials
or ledger are added. This is **not** a secret scanner; review the actual
file and assignment before permitting any delivery. The payload digest
alone is not an approval of the transport, model, instructions or schema.

`work dispatch JOB codex` on an eligible job returns **blocked** (3)
without starting a server, sending source, making a claim or substituting
a fixture. There is no switch to enable live dispatch. Existing export
permissions and the export-only supervisor do not cover coding tasks.

### Contract and offline evidence

The Blood client uses the [Codex app-server protocol](https://developers.openai.com/codex/app-server/)
over stdio. It requests a fresh ephemeral, no-tools thread and checks
the session, ChatGPT account route and reported limits using the existing
supervisor logic. Its one turn asks for a strict JSON object containing
`id`, `before`, `after` and `evidence`. The existing bounded turn reader
requires completion and usage evidence. Answers above 4096 bytes, unexpected
tools, ambiguous edits, wrong assignment IDs and unchanged replacements
are not accepted. Retries and reroutes withhold the proposal.

Satori replaces one unique literal fragment in memory. It supplies the
file path, assignment binding, provenance label and digests locally and
validates the full replacement under the same contract as the fixture.
This does not build, verify, authorize or apply the proposal.

To exercise the client without a provider, build the separate test entry
point in a new private directory outside the repository, under your normal
build-resource controls:

```sh
tmp=$(mktemp -d)
sh tests/build-codex-driver "$tmp/client"
SATORI_TEST_DRIVER="$tmp/client/driver" python3 -B tests/codex_adapter.py -v
```

For a local request-field check, export a matching Codex CLI schema to
a separate folder with `codex app-server generate-json-schema --experimental --out DIR`.
Set `SATORI_CODEX_SCHEMA=DIR` for the Python test. It compares top-level
parameter names and required keys, not full runtime compatibility.
The 0.180.0 thread schema exposes `allowProviderModelFallback` (sent as
false), not the former `disableImplicitProjectTrust` field. Neither an
empty thread nor these fields prove process isolation.

The driver substitutes a test-only main in a copy of the sources. Use
only the included local test peer with disposable packets. The driver
sends source on stdout; never attach it to a real provider. The peer
simulates protocol frames and quota data, not actual account eligibility.
The interactive test waits for the request, returns an edit, compares the
reconstructed file byte-for-byte and imports it for review in a separate
test inbox. Replay outputs are labeled `codex-replay`. They are not trusted
native completion records, nor evidence of a live coding session.

## Review coding consent and admission

**5D.3A–B, offline policy.** A plan describes the exact proposed disclosure
and one coding turn. Owner consent records agreement with those terms.
Admission is a separate decision. Neither is permission to execute a
returned proposal. This release **never admits live inference**, even if
every simulated check passes. The offline policy and supervisor digest
prevent a future launcher from silently inheriting these approvals.

Use an unused private native job. Choose an exact model ID and the absolute
path to a trusted Linux **native executable**, not a shell or Node wrapper.
The CLI hashes a regular non-symlink ELF file up to 512 MiB in chunks;
it does not execute the file or establish its publisher or model availability.
A hash is not a signature. Keep storage, parent directories and executables
under trusted owner control. Do not approve a path supplied by a worker.

```sh
expires=$(( $(date +%s) + 300 ))  # must not exceed the job deadline
./satori work coding-plan "$job" "$model" "$harness" "$expires" --json
./satori work admission "$job" --json
```

Review the actual source and assignment, model, subscription-only route,
harness identity, instructions, output schema and limits. The plan also
binds the packet, payload, exact Satori executable, expiry and policy.
It fixes one turn, 80 seconds and 4096 response bytes. A planned limit
is not runtime enforcement. Plans do not create consent. Only the owner
should issue the following command, supplying the independently reviewed
plan digest, not the adapter preview hash or an export permit:

```sh
./satori work approve-coding "$job" "$model" "$harness" "$expires" "$reviewed_digest"
```

The owner has up to ten minutes and never beyond the job deadline. The
CLI recomputes the plan under the job lock and publishes one immutable
`coding-consent.json`. Keep its digest separately. A second approval
cannot replace the first. A job with coding consent cannot fall back to
the deterministic fixture. Use `work cancel JOB` to stop the job, not
deletion or replacement of records. After consent, `work dispatch-status`
also reports coding holds.

### Included-only review

Omitting the flag preserves `coding-v1-offline`, including the original
mandatory settlement and positive meter checks. For a fresh job only,
select `coding-v2-included-only-offline` on **both** operations:

```sh
./satori work coding-plan "$job" "$model" "$harness" "$expires" --included-only --json
# Review those terms. Use only the digest of that exact plan.
./satori work approve-coding "$job" "$model" "$harness" "$expires" "$reviewed_digest" --included-only --json
```

The digest covers the policy. Neither version accepts the other's approval.
The [approved exception](subscription-policy-proposal.md) changes private
review, not live permission. In the separate local driver, v2 requires
a route-bound immutable control through expiry, with credits, overages,
alternate billing, reload and paid fallback disabled. It rechecks the
pinned observations before sending and validates their original binding
before publication. No user JSON can establish this for production.

A complete matching answer with confirmed normal shutdown may be retained
once even without a meter or a separate settlement. Missing tokens display
as null, never zero. Malformed or mismatched reports, uncertain delivery,
invalid proposals and stale sources do not qualify. A v2 review receipt
links to completion, so a later consistent settlement does not require
republication. A late dispute or lost billing evidence flags quarantine
without erasing previously published evidence. Inspect status before using
a proposal: quarantine does not recall copies already made.

`accounting_unresolved` concerns the offline ledger only; even simulated
settlement never sets `provider_confirmed`. `autonomy_blocked` stays true.
Review cannot grant execution, verification, merge, retry or another job.

### Owner-attested Codex review (5D.5A)

For a fresh job, an owner who can confirm the subscription cannot incur
extra charges can choose a third policy. This is an **offline** decision,
not verification of the account. Do not combine it with `--included-only`.

```sh
./satori work coding-plan "$job" "$model" "$harness" "$expires" --attest-no-extra-charges --json
# Read attestation and terms first. Approve only if true for this job.
./satori work approve-coding "$job" "$model" "$harness" "$expires" "$reviewed_digest" --attest-no-extra-charges --json
```

The plan displays the statement; approval records the versioned policy
`coding-v3-owner-attested-offline` in the digest-bound terms. It cannot
reuse a strict or included-only approval. It replaces the requirement for
an immutable billing control, not the checks for credits, reload, fallback,
quota, prior work, isolation or shutdown. A reported credit balance other
than null, "0" or "0.00", or incompatible included-only evidence, adds
`owner_attestation_conflict`. No operator JSON can select this policy.

The offline driver uses the same completion-bound private review rules
as v2, including unresolved accounting, quarantine and no retry. No live
turn, source disclosure or standing account permission follows from this.

### Codex connection check (5D.5B)

On Linux, use a trusted native Codex executable, **not** the npm wrapper,
with a trusted PATH and an existing ChatGPT login. No job or grant required.

```sh
scripts/check-codex gpt-6.3-astra /absolute/path/to/native/codex
```

Fleet must admit the check before the server starts. The launcher passes
only HOME and a system PATH to the server, forces ChatGPT authentication
and uses a fresh empty temporary directory. The Blood client sends only
initialization, ephemeral thread setup with fixed coding rules, account
and rate-limit reads and a visible model listing. No assignment, source
or turn request. A successful check confirms the requested model was
listed among the first 100 entries, not that inference will succeed.

Look at the last stage on failure: check the native path and version,
thread policy and directory, subscription login, usage and credit controls,
or the exact visible model name. Do not substitute another model. The
launcher reports 75 for a Fleet hold and 3 for a failed handshake or
abnormal peer shutdown. Ctrl-C interrupts the check. Client and server
timeouts are 30 and 35 seconds with two seconds of termination grace.
The launcher suppresses raw server diagnostics; Satori writes no account
or thread records. Codex itself still has access to its own configuration,
authentication and network. The read-only, no-network policy applies to
the model workspace, **not** an OS sandbox around the trusted app-server.

On Codeboy, the 0.180.0 check listed `gpt-6.3-astra`, reported 22% in
the most-used window and closed normally. This historical snapshot is
not an admission record. Offline tests in `tests/connection.py` cover
protocol shape, rejection, disconnect, cancellation and cleanup.

### Runtime rehearsal and resource profiles (5D.5C)

For filesystem and process isolation use the [contained rehearsal](contained-codex.md)
with `--contained`. The older diagnostic below does not isolate the server.

Use a **disposable** private native job, not a job you want to submit.
A rehearsal spends the setup reservation and cannot be promoted to a live
turn. The app-server receives the normal connection probe only.

Copy [resources.json](../examples/work/resources.json) outside the checkout
and adjust the values for this job. Use the same options at plan and approval:

```sh
opts=(--attest-no-extra-charges --resources "$profile")
./satori work coding-plan "$job" "$model" "$harness" "$expires" "${opts[@]}" --json
# Inspect effective_resources and the exact attestation. Owner approval only:
./satori work approve-coding "$job" "$model" "$harness" "$expires" "$reviewed_digest" "${opts[@]}" --json
# Use the consent digest from approval, not the reviewed plan digest.
scripts/check-codex "$model" "$harness" "$job" "$consent_digest"
./satori work dispatch-status "$job" --json
```

| resources-v1 field | Default | Rule |
|---|---:|---|
| stop_at_percent | 75 | 1–100; stop at or above this use in **any** provider or Fleet Codex window |
| min_available_mib | 5120 | Minimum available memory, positive integer |
| min_free_mib | 2048 | Minimum free space on job filesystem, positive integer |
| max_pressure_percent | 5 | 1–100; both memory and I/O full avg10 must be below it |
| setup_timeout_seconds | 30 | 1–30; connection client only, not an inference timeout |

Both MiB fields are bounded at 1073741824. Omit the file for defaults.
The full profile is copied into the terms when specified; the path is not.
Changing a value invalidates the reviewed digest. Editing the file after
approval has no effect. Unknown fields and versions fail closed. A profile
does not choose a model, grant authority, relax Fleet's independent veto or
change the absolute session bounds. This release accepts profiles only on
the owner-attested coding path. Older policies keep their original limits.

The launcher checks the consent, reviewed executable, packet, checkout,
empty private workspace and capacity before starting, then rechecks inputs
and local capacity with the server pipe still open. It requires 80 seconds
of consent lifetime at reservation. The client checks the provider during
the handshake. No account or task data is written into the resource profile.
The server process is trusted, **not** confined from the owner's files.

Use `./satori work cancel "$job" --json` in another terminal. Polling covers
the client wait; other phases honor the marker at checkpoints. Timeout,
cancellation or an interrupted lease does not re-open the job. A normal
finish reports `checked` only after the second check and clean server exit.
Status exits 3 even then: dispatch is still closed. The launcher serializes
guarded checks under ~/.local/state/satori-codex. A hard link named pending
keeps the claim after an unclean exit; the job must be on the same filesystem.
If present, inspect the job and prior process before manual reconciliation.
Never infer delivery or kill a saved PID from a stale record. Internal
guard commands record rehearsal facts, not a trusted live grant.

### Diagnosing a hold

```sh
./satori work admission "$job" --json
scripts/check-coding "$job"
```

The first command reads only local records. The second is an optional
Codeboy Linux diagnostic using a trusted PATH, Fleet and jq. It runs
`fleet admit codex --json` (not `fleet agent`) and samples RAM, free space on
the job filesystem and cgroup memory/I/O pressure. It uses the same resource profile as the guarded rehearsal. These snapshots do not reserve capacity or prove the provider
will bill a turn to a subscription. Missing or failed checks add holds.
Exit 3 means blocked, 2 denotes an invalid request or I/O error.

Install [Fleet admission v1](https://github.com/zntznt/fleet/blob/main/ADMISSION.md)
before updating the probe. Each capacity gate reads a single observation;
it never parses the human quota report or reuses a previous pass. Fleet
must allow every effective provider. Satori then compares Codex usage
in basis points with the reviewed profile; equality stops work. Unknown
versions, missing or stale observations, and nonzero exits cannot pass.
The plain connection-only check still uses Fleet's exit status.

Exercise both CLIs without a model or active queue:
`python3 tests/fleet_contract.py /path/to/fleet` (pass the executable).

For testing, both commands accept an optional final local observations
file (before `--json` for the CLI). See `Admission.snapshot` in
[tests/admission.py](../tests/admission.py) for a synthetic example.
Use no account identifiers, authentication data or raw provider logs.
The file is bounded to 64 KiB and is not saved. The observation must
refer to the consent digest, be no older than 30 seconds, not predate
approval and not come from the future. Checks include:

- ChatGPT subscription type, ordinary usage, consistent limit projections,
  windows below the reviewed cutoff, credit restrictions, reload and paid fallback disabled.
- Current shared quota, most restrictive usage below the reviewed cutoff, local capacity.
- Exact model, empty history, isolated tools, read-only sandbox, no workspace
  network, separate workspace, owner-store isolation and no substitution.
- Bounded termination and resolved prior work for all policies. Strict v1
  also checks settlement readiness; v2 requires the included-only control;
  v3 requires explicit per-job attestation.

These are checks on **reported fields**, not independently established
facts. Synthetic or owner-edited JSON cannot clear
`live_admission_not_connected`. A missing observation must not cause a
server to start to obtain one. There is no live billing, isolation or
settlement proof here.

**[5D.3C–E](coding-launch.md):** the test-only launcher now checks admission
before setup and again before reserving a single turn. Its Blood parent
supervises a fixed local process. Offline `dispatch-status` separates
`process` from `launch_spent` and `turn_spent`. Use `cancel` to request
shutdown. An `inspect` result is not permission to retry. Offline `collect`
is status-only, even for `simulated` completion. The separate driver tests
simulated settlement and one-time review publication. Status shows `usage`,
`reported_tokens` and `collection` separately. `provider_confirmed` remains
false. [Integrated offline validation](coding-validation.md) passed.
Live dispatch (5D.5) is still blocked. Existing export permissions never apply.

## Build order and exit tests

### 5A — Prepare the worker packet

Use an existing `work assign` document. Recompute its base using the same
bounded input list as `work brief`. Copy only those inputs, the validated
assignment and explicit return instructions into a separate delivery
directory. Pin their names, sizes and digests in an owner-only manifest.
Provide the trusted proposal packager separately; never use a binary from
the snapshot. Do not include checkout history, environment, logs, absolute
owner paths, credentials, prior answers or the owner's store. Treat source
as private: local preparation does not authorize external delivery.

**Exit:** reproduce the 4E packet from the original source without hand
copying. Compare the complete delivered file list and hashes. Reject stale
bases, oversized or unexpected inputs, links and partial publication.
A repeat with identical inputs returns the existing packet; changed inputs
cannot silently replace it. Test with paths containing spaces.

### 5B — Collect a return before automating launch

Define a single bounded return file published atomically in a dedicated
drop directory. The worker never selects an owner-side path. Support an
explicit manual delivery mode for an already approved external session;
record launch as external, not as observed by Satori. Reuse the existing
[proposal validation and import](work.md#exchange-a-worker-proposal) into
a separate, initially empty private inbox. Keep dispatch metadata outside
that inbox: authorization expects the proposal alone.

Show the assignment ID, declared origin, proposal and candidate digests,
bounded escaped diff preview, how to inspect the full diff and the next
owner decision. Mark truncation. Do not interpret worker prose as a command.
An absent return is pending until the deadline; reject late, conflicting,
wrong-assignment, malformed or oversized returns. Preserve rejected evidence
privately within limits. Never silently replace a reviewed proposal.

**Exit:** replay the preserved 4E return against its original assignment,
then test a mismatched return. Two collectors and a restart after import
but before receipt publication must converge on one immutable proposal.
No launch, candidate execution, attempt consumption or merge. This is the
first usable release even if provider access remains blocked.

### 5C — Launch one fixed local adapter

Start with a trusted deterministic test worker, not a model. Bind the
packet, adapter identity and digest, deadline, timeout and one launch
allowance to the job. No arbitrary command strings or inherited secrets.
Lock and publish the reservation before spawning. Release the lock during
the worker's bounded run so status and cancellation remain usable.
Persist bounded diagnostics and completion separately from the return.
A disposable directory alone is not isolation. Never give an untrusted
worker access to the owner's account or evidence.

**Exit:** exercise successful delivery through automatic collection, no
return, nonzero exit, cancellation, timeout, a process killed after
reservation and two simultaneous dispatches. At most one launch. An
uncertain launch remains spent: reconcile, never automatically relaunch.
A late return or a return without trusted completion cannot turn an
uncertain native dispatch into success. Do not call this AI integration.

### 5D — Connect one real coding harness, conditionally

First candidate: a subscription-backed Codex session, following the 4E
workflow. Recheck the [supervised trial restrictions](supervised-trial.md)
and applicable policy for this different task. Existing export-trial
permissions do not authorize coding or source disclosure. Require explicit
approval of the exact data and route, current quota and billing evidence,
no paid fallback, demonstrated worker isolation, bounded termination and
outstanding-hold checks and the selected accounting policy: strict
settlement (v1), enforceable included-only controls (v2), or a separately
approved supervised Codex pilot with owner attestation (v3). If any prerequisite is missing,
report the specific hold **before launch**. No provider substitution.

**Exit:** one authorized run with a fresh session, no previous solution,
no coaching and no manual packet transfer. Verify that Satori itself
launched and collected it. A rejected or incorrect proposal is a worker
outcome, not automatically an orchestration failure. Report the two
separately. Only claim native AI dispatch after this live test.

### 5E — Recover the owner decision

**5E.2:** [The manual decision view](#read-a-manual-decision-view) is
available without authorization. [5E.3](roadmap.md#5e3--local-operator-workspace)
first tests uncoached navigation and owner action, then measures owner time
against a fresh manual control. A manual result is not a live pilot.

Custom manual orders end at review. Keeping a draft or requesting changes
does not launch a worker or authorize a check. The steps below apply only
to the original Candidate task with its supported verification recipe.

From a fresh process, inspect dispatch status and the actual diff. Only
after explicit owner review use the existing `authorize`, `verify` and
`handoff` path. The worker allowance is independent of the two verification
attempts. No import, timeout, recovery or worker claim grants permission
to execute the replacement.

**Exit:** demonstrate a complete live chain or label it blocked at 5D.
Record manual transfers, interventions, owner setup and reconstruction time,
and whether the owner can identify the next decision within two minutes.
4E did not measure owner time; use a timed manual control before claiming a
speedup. Keep fixture, manual and native-live results distinct.

## State and scope

Persist separate facts for delivery, launch, return, review and verification.
A collected proposal is not an accepted change. Each status reports what
is known, what is uncertain, remaining allowance and the next permitted
action. Retain the owner-controlled records across restarts. No global
deduplication across independent jobs is claimed.

No daemon, Fleet scheduling, provider registry, automatic repair, retries,
multi-file changes, work stealing or automatic merge in this increment.
Start with **5A and 5B together**; do not wait for hosted access.
