# Satori

[Current handoff](STATUS.md) · [Product charter](docs/charter.md) · [Development rules](AGENTS.md)

**Keep projects moving while you're away, without losing control of what gets done.**

Satori is a local-first framework in development for coordinating AI-assisted work across people, tools and machines. The first milestone is a trustworthy handoff: a short account of what changed, what the evidence establishes and which decision still needs you.

> **Status: Blood CLI for local assessments, decisions and recovery.** Authorized batches can run in the background; there is no permanent scheduler. Offline examples use synthetic data. The optional supervised pilot requires authenticated access.

## What should happen overnight?

You ask for the cause of an export regression. You authorize two attempts, allow a local patch and prohibit publication. A worker restarts. A test passes, but on yesterday's revision. The missing fixture arrives after the second attempt.

Satori should return something like this:

> **Cause still unknown.** The schema check passed. The comparison covered the wrong revision, and both attempts are spent. The fixture is now available. Nothing was published. Authorize one more comparison?

A new session doesn't renew a budget. A passing test on another revision doesn't establish success. Accepting the explanation doesn't authorize a release.

**Pick up a delayed export investigation:** from the packet directory,
[wait for the pinned input](docs/recovery.md#continue-an-interrupted-investigation)
with `satori continue --run DIR --wait 300`. The remaining attempt is for
the full comparison only; no manual request ID or fallback choice is needed.

**Open the owner workspace:** [use the interactive terminal menu](docs/worker-dispatch.md#use-the-terminal-workspace) with `./satori workspace STORE`. Browse manual reviews, inspect complete changes and record a response without copying tokens.

**Browse owner situations:** [register collected manual orders and inspect what needs attention](docs/worker-dispatch.md#browse-owner-situations). Reading a situation never collects or executes a return.

**Get a second opinion:** open a current draft awaiting review and press
**A** to [ask a fresh Codex session a specific question](docs/live-codex.md#ask-a-reviewer).
Read its reasoning in the review or briefing. On an eligible **revise** or
**uncertain** finding, press **G** to [prepare a linked revision](docs/live-codex.md#turn-a-finding-into-a-revision).
Saving it does not send it or decide the original review.

**Choose work by dependency:** [save an ordered schedule](docs/live-codex.md#schedule-work-by-dependency)
and inspect it with `./satori work schedule STORE NAME`. In **W**, enter
`@NAME` to preview eligible work. A blocked prerequisite holds its
dependents, not unrelated jobs. With the [adaptive policy](docs/live-codex.md#continuity-policy),
a confirmed interruption without an answer saves a local successor while
independent, preapproved jobs continue. Uncertain delivery stops the batch.
A verified successor can [satisfy the original dependency](docs/live-codex.md#recovery-and-dependencies)
without editing the schedule. Use **W → @NAME+** to [preapprove a prepared
successor and its dependent work](docs/live-codex.md#preapprove-a-successor-and-dependent-work)
in one bounded run.

**Let a second worker use a new result while you’re away:** Choose **M → backlog name → K**
for [one conditional transfer](docs/live-codex.md#share-one-unseen-draft).
This sends the entire passing draft before you see it. Reopen it in **H** and use **C** to compare both drafts. To review first, use **H → I** instead.

**Manage a backlog:** Choose **M** in the workspace, enter a name like
`study`, then add saved jobs, move them or edit dependencies. Preview and
save without starting work. Press **W** right there and enter `3`, or
from the main workspace choose **W** and enter `@study 3` to [run at most three
attempts from an approved pool](docs/live-codex.md#live-backlog). Reorder
priorities between turns. Newly added jobs wait for separate approval.

**Return to a decision:** In **M**, use **T** to define shared checks once
or copy them from a saved job. Choose **O** to bind required drafts
and a question to a run. Reopen the backlog with **H** to [inspect the
evidence](docs/live-codex.md#return-to-an-objective), see missing results
and act on the exact draft. Use **I** to preview the ordered inputs and
[pass the required kept drafts to a follow-up](docs/live-codex.md#pass-a-whole-objective-to-the-next-worker)
without retyping the sources or their IDs.

**Implement a recommendation:** From the run, use **M** to
[turn one selected, kept result into a terminal edit](docs/live-codex.md#implement-one-recommendation).
**D1** reopens its returned change. Verification and detached Git preparation
are separate decisions.

**Run later:** In **W**, enter `480 3600` for an [eight-hour batch window
with a one-hour delay](docs/live-codex.md#batch-window-and-delayed-start).
Review the named jobs and choose `detach N` to close the terminal.

**Check a route before sending:** `./satori work route STORE ID` explains
the candidate or hold. [Workspace routing](docs/portable-work.md#choose-and-explain-a-workspace-route)
can restrict models by job, task type and subscription usage.
For a separate, explicitly confirmed [DeepSeek handoff](docs/deepseek.md), paid use is off by default.

**Continue an unsent job later:** [save a local checkpoint](docs/portable-work.md)
with `./satori work checkpoint STORE ID`. Reopening requires fresh approval.

**Interrupted work:** Type **J1**, **J2** or **J3** to open a job shown on
the overview, or **J** to browse all saved jobs. If Codex explicitly ended
without an answer, **C** can [prepare a successor](docs/portable-work.md#continue-after-a-confirmed-unsuccessful-turn).
An uncertain result is for inspection only.

**Build on a draft:** in a kept Codex review, press **I** to
[use the draft as input for new work](docs/live-codex.md#use-a-kept-draft-as-input).
Combine up to six kept references, or [schedule several consumers](docs/live-codex.md#schedule-several-consumers-of-one-draft)
with independent stop controls. Workers receive the selected text, not your review history.

**Work through independent assignments while away:** press **W** on the
workspace list to [preview an ordered batch](docs/live-codex.md#work-through-a-batch).
Choose whether a failed local text check stops the batch or leaves the
next independent assignment free to run. After reviewing each turn,
use `start N` to watch or `detach N` to close the terminal and let a Linux
user service finish the batch. Find it later with `satori work batches STORE`.

**Step away for one review cycle:** in a pending saved Codex review, press
**L** to [preview a reviewer and a conditional revision](docs/live-codex.md#one-unattended-review-cycle).
Only a validated **revise** opinion can trigger the exact follow-up you
authorized. Leave the foreground session running.

**Respond to a situation:** [preview and record a local intervention](docs/worker-dispatch.md#record-an-owner-intervention). Keep a draft, request changes, add context, defer or resume.

**Request a revision:** [Queue one assignment or inspect its blocker](docs/worker-dispatch.md#queue-a-revision). Queueing alone starts nothing. [Arm a headless controller](docs/worker-dispatch.md#run-the-headless-controller) separately to process one fresh request locally while the owner workspace is closed. [Opt into evaluated return](docs/worker-dispatch.md#return-a-checked-draft) to receive the result under **Needs review** or see a blocker. Alternatively, [permit one conditional correction](docs/worker-dispatch.md#allow-one-conditional-correction) before leaving. [Stop revision](docs/worker-dispatch.md#stop-a-revision) revokes further work without deleting evidence.

**Plan a follow-up:** [check the decision prerequisite](docs/worker-dispatch.md#plan-a-scope-check) on a fresh manual review. Confirmation and reopening [show the current follow-up](docs/worker-dispatch.md#automatic-reevaluation) automatically. Only a separate, prior [one-use permission](docs/worker-dispatch.md#authorize-one-comparison) lets **Keep draft** trigger a frozen-file comparison. No proposed code runs. Open **E** to [inspect the evidence](docs/worker-dispatch.md#inspect-comparison-evidence) after reopening.

**Add owner resources:** [pin a local reference and set the workspace opening view](docs/worker-dispatch.md#reference-files-and-opening-view). Files stay local; these actions grant no worker access.

**Check coding admission:** [review a one-turn plan and inspect holds](docs/worker-dispatch.md#review-coding-consent-and-admission). Local consent alone never starts inference.

**Preview the Codex adapter:** [inspect the local payload and run an offline protocol test](docs/worker-dispatch.md#preview-the-coding-adapter). Preview sends nothing. For a real assignment use the [separately confirmed supervised route](docs/live-codex.md).

**Try native dispatch:** [launch a fixed local fixture](docs/worker-dispatch.md#dispatch-the-local-fixture) and collect its proposal. This tests supervision, not an AI provider.

**Prepare and collect a manual job:** [package a source snapshot and inspect one returned proposal](docs/worker-dispatch.md#prepare-and-collect-a-manual-job) without launching a worker.

**Delegate the candidate-digest task:** [exchange an assignment and proposal](docs/work.md#exchange-a-worker-proposal) without applying or executing the returned code.

**Verify a reviewed proposal:** [authorize the exact return](docs/work.md#authorize-a-reviewed-proposal), then use `work verify` to check a private candidate without applying it to the checkout. Only run trusted code.

**Review the result:** [read the owner handoff](docs/work.md#read-the-owner-handoff) with `work handoff INBOX` to distinguish worker claims from checked results and see what needs your decision.

**Try it on Satori itself:** [verify a real revision](docs/work.md). Build and check a private copy with `satori work start BRIEF RUN`, then recover the evidence in another session with `satori work status RUN`. One local attempt, no model required.

**Check both revisions unattended:** [run an approved comparison](docs/work.md#run-both-revisions-unattended) with `satori work run BRIEF RUN`. Repeat with the same brief and directory to recover without repeating a spent attempt.

**Continue in another session:** [start a before/fix comparison](docs/work.md#resume-a-beforefix-comparison), then run `satori work resume RUN` and `satori work handoff RUN`. A fresh process can check the second revision without repeating the first. If the approved fix directory is temporarily absent, [wait for its return](docs/work.md#wait-for-an-approved-fix-to-return) with `satori work resume RUN --wait 300`.

**Leave a wording change to be checked:** in **J → saved job → V**,
[allow one message change before sending](docs/live-codex.md#checked-dispatch).
Satori will compare an in-scope Codex return and leave the decision for you.

**Check a specific code change:** in **J → saved job → P**, select a
[reusable exact-edit policy](docs/live-codex.md#exact-edit-policies).
You choose the acceptable replacements for one fragment in a Satori Blood
source file. Only a complete match can trigger the isolated comparison.
Use **D** for the ordinary send-only route.

**Define your own text checks:** [measure a draft against local rules](docs/verification-recipes.md#owner-defined-text-checks)
with `./satori work check-text RULES ORIGINAL DRAFT`. No Satori checkout
is required for the input files. Attach the rules to a review to see
results in the workspace and briefing.

**Choose tests per assignment:** [add assignment, dispatch or work-order
checks](docs/verification-recipes.md#per-job-test-selection) to a saved job
before you authorize it. The default checks still run.

**Verify a returned Codex draft:** select its review in the workspace and
press **T** to [preview an isolated comparison](docs/verification-recipes.md#verify-from-the-owner-workspace).
For a supported terminal draft, one confirmation runs both checks and
returns to that same decision. No second terminal or model turn.

**Return to a queued terminal check:** [start a one-use watcher and explicitly queue a comparison](docs/verification-recipes.md#automatic-verification-of-reviewed-drafts-codeboy). Run `./satori work briefing STORE` on return. For one plan, `scripts/auto-verify status STORE PLAN` shows the queue marker, evidence finding and inspection command. An interrupted reservation is not permission to retry.

## Try the read-only handoff

Build with Blood 0.0.25 (tested on Linux). No Python runtime is needed.

```sh
blood build --release -o satori
cd examples/export
../../satori assess
../../satori assess --json
```

The example reports a passing schema check and a missing comparison. The
comparison did pass, but on the wrong revision. [Packet format and trust
boundaries](docs/assess.md) · [Blood source](src/satori.blood)

To run the optional black-box tests after building, use
`python3 tests/assess.py -v` from the repository root.

## Record an owner decision

With a separate private store, `satori decide` records acceptance or rejection
of a reviewed packet with a reason. It checks the files again and refuses
stale submissions. [Set up the local store and review a packet](docs/decide.md).
The example above is deliberately not ready for approval.

## Resume a bounded investigation

The [two-attempt walkthrough](docs/recovery.md) runs a deterministic worker
across fresh processes. A missing fixture blocks comparison. An authorized
header check can use the final attempt, but a late fixture cannot grant a third.

## Inspect the inference boundary

[Preview a bounded brief and verify a proposed column movement](docs/inference.md).
The offline checks do not start inference. A separate [supervised Codex pilot](docs/supervisor.md)
can consume subscription usage and requires explicit operator checks.

[Local CPU trial](experiments/local-trial/README.md): a model reversed the column move. The verifier rejected it. Keep this comparison deterministic.

[Choosing the next export test](experiments/probes/README.md): a blinded Codex proposal, five competing explanations and a smaller unpriced alternative verified in Blood.

[Open investigation](experiments/open-investigation/README.md): a reviewer without a hypothesis menu identified possible field loss and an upstream explanation. Use the [handoff](docs/recovery.md#read-the-handoff-after-a-restart) to separate observations from permission to proceed.

## Run the experiments

From the repository root, with Node.js 22 and Python 3:

```sh
node experiments/lifecycle.mjs
node experiments/acceptance/cases.mjs python3 experiments/acceptance/assess.py
```

The first checks 1,024 combinations of decision inputs and 12 examples. The second checks 688 cases, including every way three checks could pass across two candidates and whether two reports depend on the same underlying source. The [Go, Rust and Blood candidates](experiments/acceptance/README.md) use the same cases.

[Bloodwork 02: results and reproduction steps](experiments/acceptance/bloodwork-02.md) · All four implementations passed. The study compares edit size and process timings, not production readiness.

[Bloodwork 03: recovering the last attempt](experiments/recovery/README.md) · A mixed-language race exposed a double grant. The corrected candidates passed 38 races and 36 forced terminations.

## Explore the design

- [Charter](docs/charter.md) — what Satori is for, and what it should leave to people.
- [Objective lifecycle](docs/lifecycle.md) — why an objective, an authorization and an attempt have different lifetimes.
- [Decision register](docs/decisions.md) — current choices, proposed defaults and open questions.
- [Research programme](docs/research.md) — first exercise, comparisons and reasons to stop.
- [Domain casebook](docs/casebook.md) — paired examples for science, engineering and creative work.
- [Pilot roadmap](docs/roadmap.md) — what to build and what would count as progress.

[MIT licensed](LICENSE).
