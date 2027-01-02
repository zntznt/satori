# 5D.5C.4 · One supervised Codex submission

This is a private draft route with one approval per assignment. It requires a fresh
[version 3 coding assignment](work.md#prepare-a-coding-order), a separate
**v4** approval and the trusted [contained runtime](contained-codex.md).
An offline approval, a successful connection check or a rehearsal seal
cannot be converted. Do not run the internal guard or stdio commands
directly: like the local job directory, the supervisor, installed scripts,
host tools, PATH, clock and pipes are trusted owner infrastructure. The
client checks protocol evidence, not the identity of the other end of a
pipe. Use a trusted checkout and a stable, private local filesystem.
The job and owner state directory must support a hard link between them.

## Create and dispatch from the workspace (5D.6A)

In `satori workspace STORE`, press **C** to define the assignment. Enter
a unique ID, absolute project root, relative file, objective, constraints,
acceptance criteria, and lifetime in minutes. Type **yes** to freeze a
local copy. Saving never authorizes a worker. Project files must be
outside the private store and its sibling `STORE.jobs`.

**J** lists saved jobs. Choose an ID, then **D** for the contained Codex
plan. If prompted, enter the exact model, pinned native executable and
resource profile. Alternatively provision `STORE.jobs/.codex.json` as
an owner-controlled regular file in that private directory:

```json
{
  "model": "exact-model-id",
  "harness": "/absolute/path/to/native/codex",
  "profile": "/absolute/path/to/resources.json"
}
```

These settings are not permission. Inspect the assignment and all quoted
source pages, provider terms, limits and cost attestation. Anything except
the exact **send ID** confirmation cancels at the final prompt. Existing
approvals never carry over. The plan expires within ten minutes or at the
job deadline, whichever comes first. At least 80 seconds must remain.

The foreground session streams supervisor progress. Use the installed
Linux release named `satori` beside the trusted `scripts/` directory; keep
the terminal open. The supervisor receives HOME and a minimal PATH
(`$HOME/.local/bin:/usr/bin:/bin`). As with the manual procedure, the
supervisor requires Fleet, Bubblewrap and the pinned login route.

On clean completion the menu registers the draft under its ID. If
interrupted, reopen **J** and select that ID for status or to register an
already completed result. Selecting a reserved job never resubmits it.
If another review took the name, use **+** with the retained job path and
a free name. The original manual CLI remains available below.

After registration, select the review under **All**. For an eligible
Satori terminal draft, **T** [previews and runs a separately confirmed
comparison](verification-recipes.md#verify-from-the-owner-workspace).
That comparison does not resubmit the assignment, accept the result or
authorize integration.

## Ask a reviewer

In a current **needs_review** detail screen, press **A**. This is a separate
Codex subscription turn, not another revision by the author. It uses the
workspace's existing route, quota gates and explicit disclosure. A fresh
session may use the same model as the author; it is not an independent
expert or a guarantee of correctness.

1. State your criterion as a question (one line, up to 1,536 bytes).
   For example: “Does the conclusion distinguish correlation from causation?
   Cite the claim and say what evidence is missing.” For a design brief,
   try “Could an illustrator identify which elements share a palette and
   which should be unique? Identify any ambiguous direction.”
2. Read the question. **yes** fixes it locally for this review. It does
   not send anything. Inspect the full quoted scorecard, including the
   draft, before continuing. Do not submit sensitive material.
3. Type **send opinion** only to authorize the displayed turn. A cancelled
   preview can be reopened with **A** within the 24-hour job lifetime.
   A reservation is not reusable. Keep the terminal open.
4. Read the verdict, quoted rationale and usage on the original review
   or in `./satori work briefing STORE` (JSON field `advisory`). A reviewer
   can recommend **meets**, **revise** or **uncertain**. This is not a
   check pass, a decision, or a trigger for changes or integration.

The only task content is the question, fixed instructions and a scorecard
containing the full proposed file. The author conversation, original file,
prior checks and owner history are not added. Include necessary context in
your question. The reviewer has no tools or access to external evidence.
Treat its answer as a claim and check it against the draft.

The encoded scorecard must fit 65,536 bytes. Drafts containing the reserved
marker `SATORI_PENDING` are not supported. Satori accepts only an exact
replacement of that marker with a listed verdict. The candidate itself is
never edited. Local reviewer storage is `STORE.opinions/REVISION/`; one
slot per frozen review. If the source is stale, the response changes other
bytes, or evidence cannot be validated, do not rely on a verdict. Inspect
the private job rather than retrying a spent turn.

## Use a kept draft as input

Open a current saved Codex review and choose **Keep draft**. Press **I**
to use its full proposed text as a read-only reference for a new assignment.
Enter a new ID, optionally followed by more kept review IDs separated by
spaces. Enter the objective, constraints, acceptance criteria and lifetime.
Saving is local. For example, use a kept art brief to write a print checklist.
No project file or copied prompt is needed.

Return with **B**, press **J**, enter the new ID and press **D**.
Read the order and quoted reference before typing `send ID`. The worker
receives the new assignment, a fresh `SATORI_OUTPUT` placeholder and
`context` containing only the reference text and its SHA-256. The entire
draft goes to the provider, including any sensitive text in it. Satori
does not add your decision reason, other notes, prior conversation or
earlier permissions. The result is a separate draft for review, not an
edit to the parent or a write into your project.

The child packet pins a private `STORE.artifacts/ID/DIGEST/input.json`
snapshot containing parent ID, review, proposal, keep receipt digest and
text. Keep this folder with the jobs. Dispatch checks the parent again;
a stale source or changed binding stops a send. The completed child's
review identifies the frozen input, not the parent's latest state.

To combine drafts, start in the first kept review. For example, in
`bell` enter `consistency key moth` at the ID prompt. Satori creates
`consistency` with three ordered references: bell, key, moth. The worker
gets an ordered `references` array of text/digest pairs instead of a single
`context`. Use reference numbers (starting at 1) in the objective. Private
review IDs are not added to the references. One to six distinct kept
drafts can contribute up to 16 KiB of text **combined**. Each is checked
again before dispatch. Changes do not recursively invalidate past results.

### Share one unseen draft

Use **M → backlog name → K** only when the entire possible replacement
may go to the next worker without your review. It can repeat source material.
A text match is not a privacy check. If you need to select or inspect
inputs first, use **H → I** after keeping the drafts instead.

1. Save a fresh single-file assignment with **C**. Add it to the backlog
   with **A**, gate *text*, no prerequisites. Use **T** to choose checks
   meaningful for both outputs. For example, require an explicit expected
   outcome in a scenario and the example derived from it.
2. In **K**, enter the producer ID and a new consumer ID, objective,
   constraints and acceptance. To repeat a brief, enter `new-id @prior-consumer`
   at the new ID prompt. This copies only those three text fields from
   a verified conditional run in this workspace. Inspect the text before
   confirming: it will go to the new worker. No reference, checks, model,
   limits or permission come from the old run.
   Choose a ceiling (1–16,384 UTF-8 bytes)
   and 3–10 minutes including confirmation and waiting. Each launch needs
   more than 80 seconds left. Only the default saved Codex subscription
   route is supported; no custom routing, extra charges or retries.
3. Inspect the producer and consumer previews, including the shared checks.
   Type `transfer A B` and `allow A` with the actual IDs. Use `start 2`
   to stay or `detach 2` to leave. Cancelling before launch sends neither.
   **H → run number → S** stops future background reservations, not
   an already reserved turn. The consumer ID is claimed even if held.
4. A confirmed, unchanged, passing result within the ceiling supplies
   its entire replacement and digest as untrusted reference data. No
   truncation, history, evidence or owner notes are added to that reference.
   The consumer fills a fresh output.md. Both turns use the same model
   and compare the subscription email and plan using a run-specific digest.
   Missing or mismatched account evidence blocks the reference.
5. Reopen **M → backlog name → H → run number**. Use **C** to compare the
   actual reference with the consumer’s draft and its constraints. For long
   comparisons, Enter continues and **B** stops the comparison. Look for
   a specific detail the second worker actually used. Open reviews by number.
   A receipt confirms delivery, not understanding. Neither result is kept
   automatically. If delivery is uncertain, inspect **J**; a reservation
   counts even without a result. Unused slots cannot be reused.

### Implement one recommendation

Use this when one specific recommendation should inform a real source
edit, rather than another Markdown response. The first supported target
is the installed Satori checkout’s **src/terminal.blood**. Use a trusted,
clean, committed Git checkout with the installed release, default terminal
recipe and verification tools. Keep the private workspace outside it.

1. **M → @ → run number** (or **H** inside a backlog). Inspect the recommendation
   by number. It must be required, current, passing, explicitly kept and
   at most 16,384 bytes. Do not keep it just to enable this command.
   **B** returns to the run. The whole-objective **I** can still be blocked
   by other inputs: this action intentionally selects only one.
2. At the run, **M** asks for a review number. Read the selected text,
   target and Git revision. Enter a new ID, an optional narrower scope
   and a lifetime. Confirm to save locally. Neither this nor keeping
   the recommendation sends work.
3. Choose **D** immediately after saving to preview the complete source, assignment
   and selected reference. Only a separate confirmation can submit one
   contained subscription turn. A custom route must allow both editing
   and reference input. Changed Git HEAD, dirty checkout, changed keep
   or unverified origin can block the action. **D** never grants execution.
   For an opt-in comparison before review, use **P** or **V** instead
   (see below). No fallback or automatic retry.
4. After registration and any conditional check, the review opens directly.
   Use **V** to compare the frozen recommendation
   against the proposed change. A worker’s claim is not verification.
   **T** previews an isolated comparison; check the diff and grant before
   authorizing any execution. Test the actual desired behavior separately
   if the recipe does not cover it. Failed checks do not authorize fixes.
5. If the candidate is worth keeping, record that preference. **P**
   previews [detached preparation](verification-recipes.md#preparing-a-detached-change)
   after comparison. It requires passing runtime evidence for this exact
   plan, unchanged origin, and a separate `prepare ID` confirmation.
   Satori records the destination before invoking Git. If interrupted,
   reopen the review, inspect the recorded directory and Git worktrees;
   a request alone is not a success. Never replay an uncertain attempt.
   Preparation does not commit, merge, deploy or execute that working copy.

**Optional comparison before review (Codeboy).** Immediately after saving,
or from an unsent attempt, choose **P** for a [saved list of exact
edits](#exact-edit-policies) to this target or **V** for [one plain message
line](#checked-dispatch). These are dispatch keys, not the P and V actions
inside a draft review. The recommendation alone is never an execution
policy. Use **D** if you need to inspect the proposed code first.

Read the disclosure and scope. Type `allow ID` for one isolated comparison
and `send ID` to submit one turn. Leave this foreground session open.
A matching, current proposal can be checked without waiting for another
answer. No other code change qualifies, even if the worker says it meets
the brief. Expiry, a changed keep or checkout, or a mismatching draft stops
automatic comparison. Inspect the evidence; a missing result is not a pass.
There is no automatic correction, keep, preparation or adoption.

**After interruption:** reopen the run via **M → @**. Choose the displayed
**A1**, **A2**, … for an unregistered attempt or **D1**, **D2**, … for a
registered change. The numbers belong to this screen, not permanent IDs.
An eligible saved attempt offers dispatch preview. A completed but
unregistered draft asks before registration. A failed reservation opens
its diagnostics, not a retry. **J** remains available for manual inspection.

The review refreshes after verification. Check the recorded result before
deciding. Missing, uncertain or failed checks do not unlock preparation.
The ID in confirmation phrases such as `send patch` is intentional; no ID is
needed to navigate between these steps.

### Pass a whole objective to the next worker

Open **M → backlog name → H → run number**. **I** at the run level
prepares a local follow-up. It does **not** send anything. Check the
reference order, the excluded jobs and any blockers before naming the
new assignment. A passing text check is not a keep decision. Open each
review by number and keep only work you actually want. **B** returns
to the run. Inside an individual review, **I** instead starts a manually
selected input list.

Suppose the execution order was `indigo-compass`, `silver-fern`,
`amber-kite`, `cedar-bell`. The required order was `amber-kite`,
`cedar-bell`, `indigo-compass`. Even if all four drafts were kept, the
local preview should list reviews **3 → 4 → 1**, excluding optional
review **2**. Check two things independently:

- **Order:** 1 → 3 → 4 excludes the optional draft but follows execution
  order. That is wrong.
- **Membership:** 3 → 4 → 1 → 2 preserves the required order but adds
  an optional draft. That is also wrong.

For example, after keeping a guide and its companion CLI help, choose
**I**, name a new assignment and ask it to compare references 1 and 2,
identify any contradictory advice and propose a reconciled paragraph.
Set constraints, acceptance and lifetime. Saving is local. Choose **J**
to open that assignment immediately or return and find it under saved
jobs later. Inspect the full quoted inputs before any separate dispatch.

The whole set must fit six references and 16,384 bytes combined. Each
must be current, kept and passing the run's pinned text checks. A missing
proof, changed rule file or stale input blocks transfer rather than
silently dropping a source. Keep the source batch records and checks
available through submission. A completed review uses its frozen inputs.

The local packet binds the source run and the individual keep receipts.
The downstream worker receives the new assignment and the exact draft
texts and digests. One required draft uses the reference route and
`context`; multiple drafts use the synthesis route and ordered `references`.
Reopening the saved job or returned review shows the original run key locally.
Private run metadata, owner reasons, separate leads, check reports and
earlier permissions do not travel. Sensitive material inside a draft
**does** travel if you authorize dispatch. No new work is started merely
because all drafts passed or because you kept them.

### Schedule several consumers of one draft

From a kept `card-brief`, use **I** twice to save `bell` and `key`. Save
the following in the private `STORE.schedules/cards.json`:

```json
{"version":"work-schedule-v1","jobs":[
  {"id":"card-brief","gate":"keep","after":[]},
  {"id":"bell","gate":"keep","after":["card-brief"]},
  {"id":"key","gate":"keep","after":["card-brief"]}
]}
```

Each bound input must appear directly in the consumer's `after` list with
a **keep** gate on the parent. Other dependencies do not transmit text.
Use **W → @cards**, not a bare list of IDs. For a later synthesis, keep
the outputs, create a new assignment with **I**, then add it after all
its input IDs. Ordering alone never shares a future draft. Only K offers that separate grant.

For two or more ready input consumers with **keep** gates, choose
**continue**, authorize each disclosed job and type `fanout 2` (or the
displayed count). This gives each job its own service, key and stop
control. Handoffs are independent, not atomic. Inspect **G** for each.
The services can run concurrently, but Codex turns queue within this
workspace, in no guaranteed order, before reservation. The existing
per-user supervisor lock still applies. Do not start a separate direct
turn or another workspace's dispatch during the run. A stopped or expired
queued job needs fresh authorization. The **detach** prerequisites below
also apply to **fanout**.

## Schedule work by dependency

A schedule is a saved order of work, not a timer or a standing grant.
It applies to **W → @NAME** and linked launches from a review. Ordinary manual dispatches and batches
do not consult it. Use the saved job IDs from **C** or **I**. Set `store` to the
absolute workspace path and install the [example](../examples/verification/study-schedule.json):

```sh
mkdir -m 700 -p "$store.schedules"
cp -i examples/verification/study-schedule.json "$store.schedules/study.json"
./satori work schedule "$store" study
./satori work schedule "$store" study --json
```

The read-only command checks current jobs, rules and decisions. A schedule
has one to 64 unique jobs in priority order. Every `after` ID must
appear earlier, at most once per list. All prerequisites must be satisfied.
Use regular schedule files up to 256 KiB in the private directory.

The **gate belongs to the prerequisite** and controls when other work
can follow it:

- **text** requires [local text checks](verification-recipes.md#owner-defined-text-checks)
  for this job. A current registered draft passing them can unlock a
  preauthorized dependent in the same batch. This is not a judgment of
  scientific correctness or human approval.
- **keep** requires a current draft with an explicit owner **Keep draft**
  preference. Authorize the next work separately from the review or schedule. The preference itself does not grant execution or merge.

In the example, a failed `foil-study` check holds `shader-plan`. With
**continue**, `card-brief` can still run. The owner has to keep the
brief before `card-sketches` becomes eligible. Dependencies only control
ordering. They do **not** copy an earlier draft into another prompt.
For a new task that needs the actual draft, use [a kept input](#use-a-kept-draft-as-input).

**From a review:** Open `card-brief`. Before deciding, compare what
**Keep draft** and **Request changes** mean for each direct dependent.
Satori checks the other prerequisites too. Recording a decision refreshes
the review; it does not send the dependent job. If `card-sketches` becomes
ready, press **W** in that review and choose its numbered entry. Check the
source, type `allow card-sketches`, then `start 1` or `detach 1`. Only
that job is included, even if unrelated jobs are also ready. A changed
schedule or changed evidence can require a fresh preview.

**From the workspace list:** Open **W** and enter `@study`. **ready** jobs can run now. **conditional**
jobs are previewed too, but run only if all earlier text gates pass.
**satisfied** jobs are not repeated. **blocked** jobs show why they
cannot run. One eligible job is enough for a scheduled batch. Choose
a continuity policy, preview each selected job and confirm the batch
as below. A changed schedule stops the run. A skipped dependent has
status **blocked** in `work batch-status` and consumes no turn.

Reopening recomputes readiness from current evidence, not last run's log.
A stale draft, missing checks, deferral, retirement or change request
cannot satisfy a gate. Check the saved schedule after a restart and
authorize a new batch. No unattended process restarts itself.

### Recovery and dependencies

Leave the schedule unchanged after an interruption. For example, if
`shader-plan` depends on `foil-study`, a saved `foil-study-next` checkpoint
does not unlock anything. Once a current draft is registered, Satori
checks the interruption receipt, assignment, source, deadline, references
and checkpoint at every recovery step. A similar job name is not enough.

- **text** evaluates the recovered draft against the original node's
  current rules (`STORE.checks/foil-study.json`), not a successor's rules.
- **keep** uses the explicit decision on the recovered draft. Its review
  shows the original dependents and can preview newly ready work.
- Keep the original ID in `after`. If the successor is independently listed
  as a job in the same schedule, it cannot also stand in for the original.

A resolved node reads `foil-study | satisfied via foil-study-next` and
reports `recovered_by` in JSON. Stale inputs, damaged links, deferral or
requested changes block it again. Refresh **W → @NAME** to authorize ready
jobs. Recovery never edits the schedule, reopens a stopped batch, or
forwards draft contents unless you separately bound a kept input.

### Preapprove a successor and dependent work

Use **W → @study+** to include verified, already prepared successors from
`study.json`. No second schedule file is needed. Preview without sending
with `./satori work schedule STORE study+ --json`. Plain `@study` never
selects an unsent successor on behalf of its parent.

For example, suppose `foil-study-next` is prepared, and `shader-plan`
depends on `foil-study` passing its original text checks:

1. Review the list. Expect `foil-study` ready via `foil-study-next` and
   `shader-plan` conditional. Check for any other selected jobs.
2. Choose the policy and a [batch window](#batch-window-and-delayed-start) sufficient for all selected jobs.
   Inspect each disclosure. Approve the **actual** IDs with
   `allow foil-study-next` and `allow shader-plan`.
3. If these are the only two turns, confirm `detach 2` to leave the
   workspace, or `start 2` to watch. The dependent can run without another
   prompt only after this batch's own recovered draft passes the pinned
   checks and the remaining inputs and approvals are still current.

The successor uses **its own** Codex route and the **original node's**
rules. A separate successor check file holds the job for individual review.
A **keep** gate still needs an owner decision; its dependent is not
preapproved here. No future successor, paid call, retry, new job, or
automatic restart is covered. If another interruption creates a new
checkpoint, review it separately. The usual workspace and time limits
apply. This mode does not split jobs into separate controllers.

### Return to an objective

To reopen an existing run, choose **M**, enter **@** at the backlog
prompt and select the run number. If you already have a backlog open,
choose **H**. Neither route launches a worker.

**D1**, **D2**, … open the individual changes shown. “Delivered locally”
means the kept change passed its recorded checks, the last Git observation
found the exact merged target, and the local file still matches the draft.
This does not refresh Git, settle earlier attempts or accept every input.
A pending review may block **I** (reuse all required drafts) without
blocking a delivered change. Inspect uncertain attempts in **J** from
the workspace; a matching scope is not permission to retry.

In **M**, open a saved backlog and choose **O** instead of W. Enter
`fixed` or a live attempt limit, then the decision question, the criterion
that needs your judgment and the required job IDs separated by spaces.
These fields stay in the private batch plan, not in worker prompts. Each
assignment still needs a complete, independently understandable brief.
The plan is bound to this run. Starting another run requires new grants.

Example: are the operator guide and help message accurate about stopping
work? In **M**, add both saved jobs to a backlog. Before launching, choose
**T**. Enter `guide help` as the job IDs, then `stop` as the check name.
Enter one rule per line:

```text
once work batch-stop STORE KEY
once reserved attempt may finish
exclude kills the worker
```

Finish with a blank line. Review the jobs and conditions, then type
`yes` to create the missing rule files. This does not launch work.
Choose **O** and require `guide help`. Satori checks for matching rules
before asking for launch policy or showing provider disclosures.

- `once` requires exactly one occurrence, `require` at least one, and
  `exclude` none. Text is case-sensitive and literal, not a pattern.
  Terminal input trims trailing whitespace. For size limits, use e.g.
  `bytes 1 2048`, `lines 1 12` or `max-line-bytes 0 80` (inclusive).
  Use up to 16 rules. For custom occurrence ranges or multiline literals
  the [file format](verification-recipes.md#owner-defined-text-checks)
  remains available.
- To reuse checks, enter `@guide` instead of a name to copy that job's
  validated rules from this workspace. The copies preserve the original
  bytes, not a live link. A name alone does not refer to an existing file.
- Checks belong to the job across schedules. Adding checks may invalidate
  an earlier launch preview. Only unused, eligible saved jobs can receive
  missing files. An identical file is left alone; an existing conflicting
  file blocks setup. Files publish individually; after interruption inspect
  the saved files and repeat with the same rules to fill any gaps.

Put guide first with a text gate, help after guide, and an optional
independent troubleshooting job last. With limit 2 and `continue`, a guide
pass allows help; a text mismatch skips help without spending an attempt
and allows troubleshooting. This depends on the disclosed jobs remaining
eligible and in that order. Optional work is not reserved exclusively for
failure: live reprioritization can spend a slot on it. A dependency does
not transmit the guide. To send actual text, review and keep the draft,
then use **I** with a separate disclosure and approval.

Confirm each job and the final start or detach exactly as for W. Objective
runs use one controller; no fanout or implicit prepared successors. A
successful check establishes only the stated measurements, not the truth
of the language, approval, or permission to run code.

After reopening, choose **M → backlog name → H → run number**. H shows
objective runs only, including historical versions of that named backlog.
Use the full run key to distinguish repeated decisions. If the schedule
was removed, enter its old name. The original plan, reservation records
and proofs remain under `STORE.batches/KEY`.

- At the run level, **E** toggles detailed evidence. **C** compares
  the two drafts of a conditional transfer, without recording a decision.
  **I** previews the required follow-up inputs, including blockers.
- A job number opens its current review. **V** shows the change and **E**
  its evidence. **B** returns to the same run. A changed rule or missing
  proof excludes that draft from the comparison. Inspect **J** from the
  workspace for uncertain delivery; do not resubmit a reservation.
- **L** retains one local observation per run. Include the source. The
  observation does not change the decision or launch work.
- **S** on a detached run requests a stop before the next reservation.
  A reserved attempt may finish. **R** refreshes; this is not a live feed.
  An unused slot is not a reusable grant. A missing end record is not
  evidence that the controller is still running.

### Live backlog

Choose **M → study** in the workspace to open or create a backlog.
Use the name without `@` or `.json`. Nothing is created until you save.

- **A** adds a saved job by ID. If you need a new assignment, use **C**
  in the workspace first. Enter `keep` for an owner decision or `text`
  for local text checks. This gate controls when *other jobs* may follow
  this job. Then enter the earlier IDs this job waits for, separated by
  spaces, or leave blank for none.
- **M** moves a job to a numbered position (1 is first). **E** replaces
  both its gate and its list of prerequisites. Keep prerequisites ahead
  of their dependents.
- **X** removes only the backlog entry, not the saved job. Remove references
  to it first. A saved backlog must have 1–64 jobs.
- Review the proposed order and type `yes` to save. If another workspace
  changed the backlog, refresh with **R** and redo the edit. **B** returns
  to the workspace. Saving never grants permission to run a job.

From the open backlog, press **W** to preview a run. Use **W+** instead
to include already prepared successors. Enter `fixed` to follow the saved
order, or a number such as `3` for live priority with an attempt limit.
Blank cancels. If the schedule changed while you were choosing, review
the refreshed backlog before trying again. The usual policy, time window,
individual grants and final start confirmation still apply. After a
foreground run or a background launch you return to the same backlog.
Press **R** to refresh or **B → G** to inspect background results.

From the main workspace, enter **W → @study 3** to spend at most three attempts on an approved
pool from `study.json`. Use **@study+ 3** to include prepared successors.
Without the space and number, order stays fixed and schedule edits stop
the batch.

1. Inspect the candidates. The limit must be between one and the number
   of ready and conditional candidates. Each needs a separate disclosure
   and `allow ID`. Allow room for three reviews and more than 240 seconds
   after any delay for this example. All candidates must fit that window
   because any one of them may be last.
2. Type `start 3` or `detach 3`. The number is the **attempt limit**, not
   the pool size. A failed attempt counts; a blocked dependency does not.
3. Between attempts, Satori reads the schedule again. To reprioritize,
   use **M** in another workspace on the same store, keeping dependencies before their
   consumers. You may reorder existing rows and add new IDs. New jobs wait
   for a later approval even if moved to the front. Removing an original
   row, changing its gate or edges, or losing required evidence stops work.
4. Use **G** for detached results. `not_started` means no attempt was
   reserved for that job. Open **W** again for the remaining eligible work.
   No approvals roll over.

This is one sequential controller, not a recurring service. A schedule
and candidate pool can each contain up to 64 jobs. The workspace must
have room for the attempt limit within its 64 registered reviews.
Separate-service fanout remains limited to seven jobs and is unavailable
in live backlog mode.

## Work through a batch

Use **W** on the main workspace screen to work through independent
assignments sequentially in the foreground or background. Use **L** inside a
review instead when one job depends on the verdict of another.

1. Save two or more original assignments with **C**. Each must target a
   different file. To evaluate a draft on return, install
   [owner-defined text rules](verification-recipes.md#owner-defined-text-checks)
   at `STORE.checks/ID.json` before starting. This path never builds the
   returned code or launches a reviewer.
2. Press **W**. Enter saved IDs separated by spaces in the order to run,
   for example `foil-study card-brief`. The list accepts 2–64 jobs and
   requires room for every review. Satori checks paths, not conceptual
   independence. No draft or conversation is passed to the next worker.
3. Choose a continuity policy for this batch. This choice is part of
   the saved plan, including when detached. For jobs without text rules,
   a successfully registered draft counts as **unchecked** in every mode.
4. Choose 3–1440 minutes for the shared batch window, bounded by
   each individual job deadline. Allow more than 80 seconds per turn
   plus time to review. All disclosures happen before the first send.
   Inspect each task, full source, provider terms and local rules, then
   type `allow ID` for that exact turn.
5. Enter the displayed count with `start N` to stay in the foreground or
   `detach N` to hand this batch to a one-use Linux systemd user service.
   Cancelling before this point sends nothing. Each turn still gets fresh
   subscription and capacity checks. The batch never retries, approves a
   proposal or applies a change.

### Bound the Codex response stream

For an individual saved job, optionally create
`STORE.jobs/ID/job/stream-policy.json` before dispatch. Use a private
regular file with one link, at most 1,024 bytes. Omitting the file uses
these defaults:

```json
{
  "version": "stream-policy-v1",
  "max_frames": 8192,
  "max_bytes": 8388608,
  "max_events": 512
}
```

All three limits are positive integers. After the turn acknowledgement,
every frame counts towards the transport ceiling (at most 32,768 frames)
and the byte budget (at most 67,108,864 bytes). Ignored progress messages
do not consume the separate protocol event budget (at most 512 events).
Keep the settings stable through dispatch. Missing fields, extra keys,
invalid files or out-of-range limits block the guard before claim.

These settings do not extend the deadline, change pre-acknowledgement
limits, increase the per-frame or answer-size cap, or grant a turn.
Reaching a limit without a valid completion does not permit a retry.

On return, use **J** or **L** to inspect the stream summary. The optional
`live-stream.json` record contains counters, elapsed milliseconds and
whether the reader saw an answer, usage or a terminal event for the turn.
These flags include correlated early events. A terminal event can report
failure. Only a validated receipt establishes a returned draft. The
record contains no message data, cannot reopen a grant and may be absent
after a forced timeout, interruption or storage failure.

- `transport_limit`: too many post-ack frames, including ignored messages.
- `byte_limit`: the next byte would exceed the total, including newlines.
- `meaningful_limit`: protocol events exhausted their separate budget.
- `ack_limit`: no acknowledgement in the initial 64 frames.

Older `event_limit` failures do not tell us how many events were ignored.
Do not infer the cause from measurements on a different run.

### When a detached batch is waiting for resources

Before reserving each attempt, including the second turn of **K**, a
detached controller checks Fleet and local capacity. A memory, storage
or pressure hold starts a short wait. It releases the workspace slot
between checks and backs off for 5, 10, then 20 seconds at a time. The
wait budget is at most 60 seconds per job and ends earlier if necessary
to leave more than 80 seconds for the turn. An in-flight local probe can
finish later; a late pass cannot open a reservation.

To shorten the wait, put a single JSON integer in
`STORE.jobs/.capacity-wait.json` before detaching. For example, `15` allows
up to 15 seconds; `0` checks once without waiting. Missing means 60.
Values outside 0–60 or invalid files block launch. The controller binds
this setting at detach and rechecks it before reservation. The setting
does not change the quota cutoff, resource thresholds or billing rules.

- **G** shows controller status. For objective runs, **H** also shows
  the hold. Refresh to see changes. Use **S** in the handoff or
  `work batch-stop STORE KEY` to prevent later reservations.
- If capacity recovers, the same running controller rechecks the launch
  configuration and job eligibility. A wait does not authorize a new
  worker, extend a window or restart a stopped controller.
- Fleet or quota vetoes, an unavailable probe or a missed deadline stop
  the batch. No provider turn is attempted by the capacity probe.
- Capacity can change again after reservation. Later checks still veto
  submission. Inspect **G**, **H** or the saved job in **J** for available
  diagnostics. A late veto does not refund an attempt. Missing evidence
  is not permission to retry.

### Reading a stopped dispatch

- **G** or **H**: `held_before_submission` means a capacity veto stopped
  this attempt before consent or the supervisor explicitly reported a
  pre-claim hold. No inference started for that attempt. An attempt is
  still spent. A consumer hold does not undo the producer's work.
- **J** or **L**: when a supervisor hold is recorded, inspect the saved
  job for the failing checks, observations and limits. Memory and storage
  are in MiB. Pressure is the higher of memory and I/O full avg10; quota
  is the highest observed Codex window. Unknown is not zero. A later
  passing probe does not explain a past hold.
- The diagnostic record contains labels, numbers and the consent digest,
  not raw process output. Missing measurements do not imply a pass.
  A post-claim sample is diagnostic only, not proof of delivery.
- `inspect` means evidence is insufficient or inconsistent. Older text-only
  supervisor notices remain advisory; absence of a claim alone proves
  nothing. Inspect the saved job before making a new decision. Never
  replay the original grant.

### Batch window and delayed start

At the **W** time prompt enter a total lifetime in minutes, optionally
followed by a space and a positive start delay in **seconds**. For example:

- `30` permits this batch to begin after confirmation, within 30 minutes.
- `480 3600` opens an eight-hour window and waits at least one hour from
  window entry. That leaves at most seven hours to finish.
- `1440` is the maximum one-day window. It does not repeat daily.

The timer starts **when you enter the window**, not when you finish the
disclosures. Confirmation is always required. Review, delay and queue
time all consume the same window. Each job retains its own earlier
deadline, so save assignments with adequate lifetimes. A long window
doesn't increase workspace capacity, authorize unseen jobs or guarantee a full
night of work. Use `detach N` before closing the terminal.

A delayed controller waits without taking the workspace Codex slot or
issuing a turn grant. **G** shows the window and batch key. Use
`./satori work batch-stop STORE KEY` to cancel a detached wait or prevent
later attempts. No automatic retry of a reservation, restart or renewal.

The batch pins the exact turn terms with the maximum expiry disclosed.
At dispatch Satori can shorten only that expiry. A fresh consent expires
within ten minutes and no later than the approved batch and job deadlines.
The 80-second turn limit and subscription checks are unchanged. This is
not an extended grant for individual dispatch or review loops.

### Continuity policy

| Enter in W | Text check fails | Confirmed unsuccessful turn without an answer |
| --- | --- | --- |
| `stop` | Stop | Stop |
| `continue` | Advance | Stop |
| `handoff` | Stop | Save a successor and stop |
| `advance` | Advance | Leave recovery to the owner and advance |
| `adaptive` | Advance | Save a successor and advance |

**Advance** only considers remaining jobs you already approved. A failed
job does not satisfy any prerequisite. For example, if B needs A's text
checks to pass and C is independent, `adaptive` can save A-next, skip B
and run C. Declare dependencies in a schedule. Manually listed IDs are
your assertion of independence.

A [successor](portable-work.md#continue-after-a-confirmed-unsuccessful-turn)
is a local checkpoint, **not another turn**. Open it from the overview or
**J** to choose a provider and grant fresh approval. No automatic fallback,
new spending or inherited permissions. A completed successor can satisfy
[its original schedule gate](#recovery-and-dependencies).

Only an eligible, verified closure from this batch's own consent can
trigger this behavior. All modes stop on uncertain delivery, admission
failure or stale inputs. If recovery checks fail (including an unavailable
`ID-next` name), inspect **J**. A stopped batch never restarts itself.
**G** and `work batch-status` distinguish `handoff_prepared` from
`closed_without_answer`. A finished controller means the approved list
was processed, not that every assignment succeeded.

### Detached batches

For **detach**, use a session with a running systemd user manager,
`XDG_RUNTIME_DIR` and one saved Codex route (`STORE.jobs/.codex.json`).
Keep the release, supervisor and workspace in place. After a confirmed
handoff you can close the terminal. Surviving the last logout depends on
the host keeping the user manager alive. The service does not restart
after interruption or reboot, extend the approval window or pick up new
work. If handoff is uncertain, inspect the saved jobs before doing anything
else.

```sh
./satori work batches STORE                 # background keys, jobs and controller states
./satori work batch-status STORE KEY        # controller and per-job outcomes
./satori work batch-stop STORE KEY          # prevent the next attempt
./satori work briefing STORE                # read returned drafts
```

On reopening the workspace, **N** and **B** counts cover all registered
reviews, regardless of the current filter. These are not schedule gates.
**G** shows background job results and batch keys; **R** refreshes the
snapshot and **B** returns to the list. The overview previews up to three
unfinished or stopped batches. Satori probes at most three potentially
active services per view. A confirmed active service does not establish
that the model is generating. Finished means the controller ended normally,
not that the owner accepted the drafts.

Stop is cooperative: a reserved attempt can still finish. A claim alone
does not prove the service is still running. Check the active unit with
`systemctl --user status satori-batch-KEY.service`; completed units are
collected. Use `work batches STORE --json` for controller states and
`work batch-status STORE KEY --json` for per-job results.

The local records in `STORE.batches/KEY` report historical batch
results (**passed**, **failed**, **unchecked**), not code correctness.
**not_started** means no attempt recorded by this batch; **inspect** means
an attempt has no confirmed result yet. Inspect **J** before acting.
A later manual send is not reflected in this historical view. No batch
file authorizes resumption. On interruption, completed drafts remain
available and unsubmitted jobs require fresh approval.

## One unattended review cycle

Use **L** inside a current, unanswered saved Codex review **before** a
reviewer has been dispatched. This is separate from **L** on the main
screen (live status). Use it when you know how to fix a failed criterion
in advance. When the next step depends on the reviewer's reasoning, use
**A** and decide what to do after reading the answer.

1. If there is no saved revision, prepare one with **F**. Describe the
   correction precisely, e.g. “Shorten the notice to 100 characters;
   keep the key and destination.” Confirm the local save. An existing
   eligible, unsent ordinary revision is reused instead. The parent
   objective, constraints, acceptance criteria and original source stay
   fixed. This consumes the normal child slot, not a second revision slot.
2. Save the review question, e.g. “Is the notice at most 100 characters
   and does it tell the user which key opens the change?” A saved question
   is reused. Both saved inputs remain local if you cancel the loop.
3. Choose a shared 3–10 minute authorization window, capped by both jobs'
   deadlines. Review the **conditional** plan first. Type
   `on revise ID-rev` with the displayed child ID to allow that one turn
   only on a validated **revise**. Then review the scorecard disclosure
   and type `send opinion` to start. Without both confirmations neither
   turn is submitted. Keep the terminal open; no more input is needed.
4. The reviewer runs first. **Meets**, **uncertain**, an invalid result,
   cancellation, a changed parent history or insufficient time stops
   automatic follow-up. Only **revise** can start the already reviewed
   child. No reviewer prose is added to the worker prompt. Each turn
   still gets its own admission and subscription checks. The window
   must leave more than 80 seconds to start the second turn.
5. Inspect the parent opinion and any registered child with
   `./satori work briefing STORE`. **J** shows saved jobs, including a
   fallback that was never sent. A saved fallback is not evidence that
   the worker ran. Neither review is answered by the loop.

This is a foreground process, not a daemon. It starts at most two turns
and never executes a proposal, merges, retries or starts a further cycle.
The local `STORE.opinions/REVISION/loop.json` records the two plan hashes,
review, decision history digest and deadline. It grants no permission
to resume. If interrupted, inspect the reservations; never repeat a
spent turn. A later manual dispatch requires its own confirmation.

## Turn a finding into a revision

On an unanswered Codex review, **G** is available for a **revise** or
**uncertain** opinion when the saved parent and revision slot are eligible.
Use this to act on a finding without asking the reviewer to rewrite the
draft or recording a decision on your behalf.

1. Read the quoted reason as an unverified claim. Type `use` to forward it
   exactly, or write the feedback you want the worker to receive instead.
   Feedback must fit one nonblank line of 1,536 bytes. Blank cancels.
   The review question and private history are not automatically forwarded.
2. Compare the finding with the existing constraints. Type `keep` to
   preserve them. If they prevent the fix, type `replace` and supply the
   **complete** constraints for the child. Restate any limits you need to
   preserve. Only this field can change: the objective, acceptance criteria,
   target and original source stay fixed.
3. Review the child brief, choose a lifetime and type `yes` to save
   locally. This occupies the same single `ID-rev` slot as **J → F**.
   Neither the current draft nor its decision history changes.
4. Open **J → ID-rev** to inspect the new assignment. Dispatch requires a
   fresh confirmation. The saved reviewer evidence, selected feedback and
   child assignment must still match. A changed parent decision or missing
   reviewer evidence can block dispatch. No parent permission carries over.

For example, a reviewer might find that two allowed phrasings both omit
a necessary keystroke. To permit a third phrasing without broadening the
target, replace the wording restriction with “Change only the message;
include the verified key and preserve all behavior.” If the objective or
acceptance criteria themselves need changing, start a new assignment.

A **meets** opinion does not offer **G**. For an existing owner change
request use **J → F**; the owner's recorded feedback takes precedence.
The [linked revision limits](#carry-feedback-into-a-linked-revision-5d6b)
also apply here.

## Checked dispatch

Use **J → job ID → V** for a new assignment on the installed Codeboy
checkout's `src/terminal.blood`. **D** remains send-only. The verification
choice is local, per job, and not included in the model prompt.

1. Ask for a wording change to one plain `send("...")?` message. Identify
   its line in the frozen file. Use a line with just one such call.
2. Review the disclosure, enter that 1-based line number and choose a
   lifetime of 1–15 minutes. The check deadline cannot exceed the job's.
   Read the selected text, pinned inputs, checks and resource limits.
3. Type `allow ID` for this conditional comparison, then `send ID` for
   the separate one-turn Codex permission. Neither answer substitutes for
   the other. Leave the foreground session open; no further input or
   watcher is needed on the successful path.
4. On return, open the review or run `./satori work briefing STORE`.
   Inspect the wording yourself. Check results cannot judge clarity.
   Nothing is accepted, applied, committed or merged.

The selected message must be nonblank, 1–512 printable ASCII bytes,
without double quotes, backslashes or dollar signs. Satori compares the
entire returned file with the frozen prefix and suffix. Only the selected
literal can change. An out-of-scope draft stays available for review.
Changes to the source inventory, recipe, tools, owner history or release
can also stop the comparison. A queued comparison can expire before it
runs. Never treat an absent result as permission to repeat a reserved job.

This is not a background service. The conditional permission lives in the
dispatch process. Reopening a job never starts a new send or activates a
missed check. After a clean return Satori binds the exact eligible plan
to a local `STORE.jobs/ID/return-check.json` receipt, then uses the existing
[one-use queue](verification-recipes.md#automatic-verification-of-reviewed-drafts-codeboy).
If interrupted, inspect the queue and evidence. A receipt alone does
not establish pickup or completion. For terminal drafts only, use **T** for
a separately reviewed comparison when none was queued.

## Exact-edit policies

Use **J → saved job → P** to allow one of several specific edits to a
direct child of the installed checkout's `src/` ending in `.blood`.
For example, to let Codex choose between two excerpt lengths in
`src/manual_review.blood`, install the [example](../examples/verification/preview-lines.json)
beside your saved jobs. From the checkout, with `store` set to the workspace path:

```sh
mkdir -p -m 700 "$store.jobs/.policies"
cp -i examples/verification/preview-lines.json "$store.jobs/.policies/compact.json"
```

1. Create an assignment for that file. Describe the goal and allowed edits
   in the assignment itself, e.g. “Keep the most context within a 16-line
   budget. Change only the review_lines limit from 24 to 12 or 16.”
   The policy file is local and is **not** sent to Codex.
2. Choose **P**, review the disclosure and enter `compact` without the extension.
   Inspect **every** alternative as code before typing `allow ID`, then
   `send ID`. The file is reusable; the permission is not.
3. Leave the session open. Satori compares the entire returned file against
   the versions computed before dispatch. Even an extra whitespace change
   leaves the draft for review without running it. Changing the policy file
   affects future selections, not the alternatives already authorized.

Use a private, owner-controlled directory and regular JSON files (16 KiB
maximum, no extra fields). Set `version` to `exact-edit-v1`, `file` to the
assignment target, `before` to a fragment appearing exactly once, `choices`
to 1–8 distinct replacements different from the original, and `minutes`
to 1–15, capped by the job deadline. Each fragment must be nonblank and
at most 2,048 bytes.

The policy selects edits, not commands. The same release build and terminal
regressions run on both versions. To add checks before dispatch, configure
a [job recipe](verification-recipes.md#per-job-test-selection).
A pass does not establish that a new
behavior meets its acceptance criteria. No draft is applied or merged.

## Review, then submit

From the Satori checkout set `job` to the absolute unused native job
directory, `model` to a reviewed exact model ID and `harness` to the
absolute pinned native binary (not the Node launcher). Set `profile` to
your reviewed [resource profile](../examples/work/resources.json). Use
an expiry within ten minutes and the job deadline; leave at least 80 seconds.

```bash
opts=(--live-once-no-extra-charges --resources "$profile")
./satori work adapter-preview "$job" codex --json
./satori work coding-plan "$job" "$model" "$harness" "$expires" "${opts[@]}" --json
```

Inspect the **entire** assignment and target file, model, resource policy,
hashes, release, expiry and attestation. These are the source data disclosed
to the selected subscription. Confirm the account cannot incur extra costs;
balance and usage checks alone cannot establish this. No approval by default.
Only after the owner authorizes these exact terms, use the plan digest:

```bash
./satori work approve-coding "$job" "$model" "$harness" "$expires" "$reviewed_digest" "${opts[@]}" --json
```

Use the **consent** digest returned above, not the plan digest. This next
command can disclose the file and consume subscription usage:

```bash
scripts/check-codex --submit-contained "$model" "$harness" "$job" "$consent_digest"
./satori work dispatch-status "$job" --json
```

## Interruption and review

- Use `./satori work cancel "$job"` from another shell. Cancellation
  cannot withdraw data already sent. The supervisor stops the local
  processes; it cannot prove cancellation at the provider.
- Fleet, quota, local capacity, account and source are checked again in
  the same setup session. The setup timeout belongs to the resource profile;
  the 80-second lease also bounds the turn and shutdown. Only this wrapper
  selects the contained route. No fallback to the diagnostic route.
- One synced live-turn.json consumes the send **before** the write.
  This means at most one Satori turn/start, not exactly-once provider
  processing. Unknown delivery, timeout, lost lease, malformed response,
  or an unresolved pending marker: inspect locally; never retry the job.
- live-usage.json records a reported token count or an unknown meter,
  not a bill or settlement. Missing evidence never means zero cost.
  Accounting stays unresolved. An invalid draft can still have usage.
- Only a clean shutdown and a bound completion with status `review`
  release a proposal for inspection at inbox/proposal.json. Treat the
  replacement and evidence as untrusted data. A stale target, damaged
  receipt or any other status is not a reviewable result. Nothing is
  automatically executed, applied, verified, published or merged.

Run `python3 -B tests/live_turn.py -v` with a built release for offline
supervisor tests. These substitute a local peer in a disposable script
directory, not the real login or service. See tests/codex_boundary.py for
the separate namespace canary.

## Owner workspace (5D.5C.5)

Open `./satori workspace STORE` with an existing private store. **L**
takes an absolute job path after the supervisor claims it. **R** reads
another snapshot. This view does not hold the job lock between refreshes,
register anything, send a turn or imply that the provider accepted it.
A failed, interrupted or cancelled run is not a new permission.

After clean completion use **+** to register the job by name and path.
The workspace checks the receipt, usage, original packet, frozen target
and exact inbox draft, and pins this review across restarts. The source
may subsequently become stale or unavailable. Registration doesn't need
the old executable or a provider connection.

Select the named review. **V** shows the full changed span, **E** shows
evidence, **H** shows decision history. Reported tokens are not a settled
bill. Keep, request changes, defer, add context or pin a reference locally.
The workspace rechecks evidence before confirming a decision. A request
for changes records feedback only: no controller, retry, scope check,
source modification, merge or additional subscription usage.

## Carry feedback into a linked revision (5D.6B)

**Request changes** still records a local decision, not permission to send.
Under **J**, select the completed job by its original ID. **F** prepares
a separate revision for a current, registered workspace draft. With an
existing change request the workspace uses that request's exact feedback.
For a still-pending review it asks for a reviewer comment instead; this does
not answer the owner review. No private notes, reference files or unrelated
history are included. Do not include secrets in feedback.

Review the feedback, supply a new lifetime and confirm the local save.
Open **J** and select `ID-rev` to inspect the child. Submission requires a fresh
plan and explicit confirmation. Use **D** for send-only dispatch. The same contained
adapter, subscription controls, capacity gate and one-shot reservation apply.
An earlier decision, plan, consent, or worker session is never reused as a grant.

The worker receives the original source and assignment criteria, plus the
previous changed span, feedback, and opaque lineage identifiers. It must
return one edit against the original, not a patch on top of an applied
draft. Repeating the prior replacement does not produce a reviewable
revision. A completed child is registered independently and identifies
its parent and feedback. Neither proposal changes the checkout.

This path is limited to jobs stored under `STORE.jobs/ID/job` registered
under the matching ID. A kept, deferred, stale or damaged parent cannot
start a revision. Each parent has one revision slot; subsequent work
continues from the child. The resulting ID must fit 96 bytes, feedback is
one nonblank line up to 1,536 bytes and each side of the changed span must
fit 16 KiB without truncation. A missing or inconsistent revision sidecar
blocks dispatch. Preserve interrupted folders and inspect them rather than
replaying a spent job. This is a supervised workflow, not automatic retry.

## Diagnosing a spent live turn

Read `./satori work dispatch-status JOB --json` (the `next` field), reopen
the job under **J**, or inspect **L**. A failed submission also displays the
local status when available. Do not repeat a reserved job. These details
cannot establish provider delivery, billing, authorization or safe retry.

The client can record a small **live-failure.json** sidecar after reserving
a turn. It contains only the request seal digest and two allowlisted local
codes. It records no frame, provider error text, prompt, answer or account
information. It never changes the guard receipt or grants authority.

- **write**: writing the request to the local pipe failed.
- **ack**: the client was waiting for a valid turn-start acknowledgement.
  For example, ack/eof means the stream closed during that wait.
- **events**: the reader had accepted a turn ID, but did not obtain a
  valid complete session. Examples include a missing completion, an
  oversized answer, conflicting usage reports or a duplicate answer.
- **proposal**: the session reader returned, but a policy veto, absent
  answer, schema error or rejected edit prevented a usable proposal.

The read side checks the seal and renders only known phase/reason pairs.
This is local diagnostic context, not authenticated provider evidence.
When no sidecar exists (including older jobs, abrupt termination and
timeouts), status reports the last observable file marker, not an inferred
cause. A ready marker without a successful handoff is not a review.
