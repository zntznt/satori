# From a decision to a verified change

Release criteria against d6e48c4. This document grants no permissions.
One release. See [charter](charter.md), [current handoff](../STATUS.md)
and [existing verification and Git path](verification-recipes.md).

## Owner outcome

Return to an engineering recommendation, choose what to pursue, and get
a tested change in a separate worktree without translating the recommendation
into a new prompt, copying files or reconstructing the run. The final decision
is whether to take that exact change further. A reasoned rejection is useful
but does not count as delivery of the implementation path.

## First real assignment

The workspace summary in src/terminal.blood groups unfinished and stopped
controllers. Can an owner tell when to wait, when to inspect a stopped
run and when status is unknown? Detailed rows already help. Investigate
whether the summary obscures the distinction, particularly with more than
three entries. Never infer service liveness from a claim, failure from a
missing marker, or permission to retry from an unused slot.

Use the controller status contract and terminal rendering as evidence.
Cover a waiting service, a finished failure, an interrupted or unknown
controller, and a mixed list. Preserve existing detail, hold reasons,
commands, grant semantics and privacy. No scheduler or retry policy change.
If the evidence does not warrant a change, stop and report why. Do not
manufacture a defect. The earlier failed trial is closed, not a fixture
to replay or a confirmed diagnosis of resource pressure.

## Build sequence

1. **Map the actual path.** Trace K → H → I, contained coding orders,
   recipe eligibility, and detached preparation on the current release.
   I currently builds a reference-based assignment; K's consumer writes
   output.md. Neither is a license to modify a repository. Identify
   precisely where a real target and a kept recommendation cannot travel
   together. Verify recipe support for the new assignment before dispatch.
2. **Integrate one local implementation action.** From the selected
   current, passing, kept recommendation, preview its origin, exact input,
   target base, requested behavior, limits and exclusions. Let the owner
   narrow the brief or cancel. Use the existing kept-input and coding
   packet mechanisms. Select one recommendation explicitly; do not silently
   send every required draft or reinterpret whole-run I. Bind the target
   to one clean repository revision and one regular file. Keep run IDs,
   reasons, other drafts and local paths out of reference data. Recheck
   evidence, history and target at save and dispatch. Saving sends nothing.
3. **Carry the return to a real decision.** Show the exact candidate diff,
   originating recommendation and unmet criteria. Expose the existing
   verification preview, scoped execution and detached preparation through
   the return path. Reuse the existing verifier and Git adapter; no second
   execution engine. Keep check results separate from design judgment.
   Decline, request changes or prepare this exact verified change. No
   automatic correction turn. Reopening must recover the next action.
4. **Prove it on real work.** After integration, freeze the tested release
   on a clean base. Satori itself runs A (investigate), B (recommend from
   A's passing draft), then, after selection, C (implement against actual
   source). A and B use one fresh conditional disclosure, C a distinct
   reviewed coding grant. Three subscription turns maximum; no paid usage,
   retries or alternate providers. No grant is implied by this plan.
   Review C before authorizing execution. Run the existing terminal recipe
   plus a focused behavioral check for the specific failure; arrange that
   check independently of C. Confirm it distinguishes baseline and candidate.
   Prepare the exact verified bytes in a new detached worktree with separate
   permission. Do not commit the candidate, merge, deploy or touch the
   active checkout. Those are separate decisions.

## Parallelism and ownership

One integrator owns shared contracts and release assembly. After the trace,
use up to three isolated workstreams: (1) kept recommendation to target
packet, (2) verification and preparation eligibility, (3) owner navigation
and behavioral acceptance. Freeze shared types and fixtures first; serialize
overlapping edits. Respect Fleet conservation, one heavy build lane and
fresh quota checks. A → B → owner choice → C is sequential, never speculative.
A fresh reviewer checks authority and actual utility against the charter
before delivery. No extra planning rounds or approvals for normal engineering.

## Release criteria

- A new implementation consumes a specific recommendation, not merely its
  title. The owner can trace recommendation → diff → evidence → worktree
  after restarting without consulting chat.
- The observed change resolves the selected issue. Compare before/after
  behavior and regressions. Text matching alone is insufficient. The
  prepared worktree differs only at the approved path; active HEAD, index
  and files are unchanged by preparation.
- Changed base, withdrawn decision, stale evidence, out-of-scope edits,
  failed verification, interrupted preparation and uncertain delivery do
  not silently advance. Old grants and reviews keep their meaning.
- Compare with the manual route: what needed retyping, how often the owner
  intervened, which corrections were needed and what had to be reconstructed.
  Do not claim time savings from command counts. If the trial or preparation
  is blocked, state the exact last successful step; do not substitute
  external orchestration, a generated draft or passing fixtures for delivery.

Out of scope: arbitrary repositories, multi-file editing, new providers,
remote scheduling, self-merge, a generalized plugin framework or visual redesign.
The single terminal file is a pilot constraint of today's verified adapter,
not a permanent product rule.
