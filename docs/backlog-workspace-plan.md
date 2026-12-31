# Backlog workspace: leave work, return to decisions

Proposed release · baseline 229e0db · one delivery, not a sequence of owner approvals.

## The job

I organize a backlog, authorize bounded work and leave. When I return, even
in a fresh terminal, I can tell what happened, what is still moving, what
needs me, and what will happen if I do nothing. I can inspect a result,
change direction and continue eligible work without copying IDs or
reconstructing a conversation.

Success is a useful returned artifact and a correct next decision. The
[roadmap's two-minute return target](roadmap.md#when-to-call-the-first-work-loop-useful)
is a usability target, not a stopwatch assignment for the owner. It is
not met merely because scripts pass.

## What the owner sees

Open M and choose a backlog. Show attention first, then current work,
then upcoming and completed items. Preserve priority numbers even when
filtering. Example (illustrative, not live telemetry):

    study   1 decision   1 waiting   1 ready    refreshed 14:32 UTC
    Run 7c…   background controller active   1 of 2 attempts reserved
    1  outline   draft returned · text checks passed · review draft
    2  figures   waiting for owner to keep outline
    3  caption   ready · added after approval · not in this run
    Next: review outline. Keeping it clears one gate; figures still needs approval.

Every row opens a detail view with objective, expected output, current
eligibility and reasons, relevant attempts, evidence and available actions.
Expose the full key in details, never require typing it. Provide attention,
active, waiting, finished and all views. Keep selection on return. Present
blocked jobs separately from human decisions. If there is no work, say
whether to create a job, grant a run, wait, or inspect damaged records.

A watch view refreshes while open, shows observation time and returns to
the same selection. No polling during an edit or confirmation. Keep manual
refresh. Detached work is the leave-and-return route; foreground work
remains attached with progress, not a second interactive controller.

## Integrated build order

1. **One trustworthy read model.** Extract the validated plan and progress
   reader from work_batch.blood so the CLI and workspace cannot disagree.
   Discover foreground and detached plans, including older plans, without
   requiring background.json. Match by validated embedded schedule name
   (normalize the prepared-successor suffix), retain its digest, batch key,
   item and successor identity. Separate current membership from history.
   Never associate by job ID alone. Distinguish prior versions, removed
   rows and concurrent runs. Manual batches without a schedule remain in
   their existing views. No new authoritative store.
2. **Watch and understand.** Join schedule_view, recorded attempts and
   results, controller observations and registered reviews into a snapshot.
   Render the overview, filters, drill-down and watch mode above. Show
   approved pool, spent/maximum attempts, deadline, next eligible job and
   stop reason when known. Reuse the bounded service probes in terminal.blood.
   Bound detail reads to visible rows, avoid rescanning all historical
   results per refresh, invalidate cached data on change and label stale
   or incomplete observations. Verify Blood input/refresh behavior early;
   use an explicit interruptible watch mode, not an always-running daemon.
3. **Decide and steer in place.** Open the existing review, diff, evidence,
   context, reference and revision flows for the exact returned draft.
   Show the effect on dependents before confirmation. Return to the same
   backlog and recompute eligibility. Wire the existing background stop
   command to a selected run with a confirmation; it prevents future
   attempts, not a promise to kill an in-flight turn. Keep M edits and
   W/W+ approvals. Let the owner inspect interruptions and use supported
   continuation paths. If no supported action exists, explain why.
4. **Recover and deliver.** Reopen with no chat or in-memory state.
   Exercise an actual bounded assignment through the installed candidate,
   reconcile results and persistent history, and fix gaps in the same
   release. Update operator guidance and roadmap status to match shipped
   behavior. Commit coherent units, install the verified release once and
   report the outcome, remaining limitations and any genuine owner decision.

The read model comes first. Rendering and action integration can then
proceed against the same interface. Keep observation separate from commands;
use the existing command validators and re-read the exact target before
any mutation. Do not pause for approval between engineering units.

## State and authority rules

- Controller activity is not proof of model activity. A reservation without
  a confirmed result is not a success, a failure, or permission to retry.
  Show the last confirmed event. Use unknown/inspect when evidence is missing.
- Report attempt outcomes, check outcomes, owner decisions and permission
  separately. A passed check is not a kept draft. A kept draft is not a merge.
  A finished controller does not mean all jobs succeeded.
- Reordering does not change historical attribution. Live priority applies
  only within the approved pool; additions need approval. Explain fixed-run
  invalidation and gate/edge changes before saving. No silent resumption.
- Use stable identities, not screen positions, across refresh. A superseded
  draft, changed schedule, uncertain delivery or damaged record must not
  enable an action. Keep unrelated valid work visible.
- Keep these views independent of model names. Reuse configured policies,
  budgets and review actions. No new provider, paid fallback, generic plugin
  system, web dashboard, distributed scheduler or automatic merge in this release.

## Release gate

Use a real, useful, reviewable Satori improvement on disposable inputs,
not a greeting fixture. Choose two independent files and one dependent
task with a keep gate. Use the existing subscription route only if current
quota, capacity and per-job grants permit. No paid overages. Leave actual
owner preferences to the owner. Preserve the draft and its evidence.

| Scenario | Required result |
| --- | --- |
| Launch, close, reopen during a detached run | Correct backlog, known activity, remaining budget and last confirmed event; no relaunch. |
| Come back to a returned draft | Open actual diff and evidence from the row; explain what waits on the owner and what continues independently. |
| Decide, then revisit | Show changed dependency state and exact missing authority; never infer a grant. |
| Reorder, add a job, or reuse an ID in another backlog | Preserve attribution and never execute a newly added job on old authority. |
| Stop, crash after reservation, or lose controller evidence | Distinguish stop requested from stopped; retain spent attempts and offer inspection rather than retry. |
| Multiple runs, stale selection, damaged history | No wrong-target action or false progress; unaffected items remain usable. |

Exercise failure paths deterministically with offline peers. Use the live
run for useful work, not for manufacturing failures. If live execution is
unavailable, finish the implementation and report the live gate as pending.
Do not describe offline success as a completed field trial.

## Delivery agreement

One implementation authorization covers this release within existing
permissions. Interrupt only for a material scope or safety decision, access
that genuinely blocks the work, or a real owner judgment. Report progress
at meaningful outcomes, not after each control or test. Reassess the next
release from observed friction, not a preselected queue of extra buttons.
