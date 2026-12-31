# Unattended objective completion: one decision after time away

First bounded implementation delivered; see [STATUS](../STATUS.md) for evidence and remaining gaps. Supersedes the workspace-first plan at 549a884. Baseline:
229e0db. This is a delivery plan, not a new authorization or a claim that
these capabilities have shipped. One implementation cycle, one release.
Track progress in [STATUS](../STATUS.md), not by rewriting the release
criteria after a run. Apply the [independent alignment review](../AGENTS.md#independent-alignment-review)
at the release decision. See the [charter](charter.md) and [work-loop criteria](roadmap.md#when-to-call-the-first-work-loop-useful).

## Outcome and limits

An owner delegates a named decision, leaves, and reopens Satori in a fresh
session. The approved work has advanced as far as its inputs and permissions
allow. The owner can see the answer or the precise remaining question, inspect
the evidence and act without reconstructing a transcript. A justified stop
is useful, but is not completion. A completed batch is not a verdict.

The first scope is one local software project, one existing subscription
route and one bounded schedule. Build the product in Blood. Reuse the
current editor, detached controller, verification, review and input paths.
No new provider, daemon, generic workflow language, automatic merge,
automatic disclosure of unseen drafts, or general activity dashboard.

## Field case: can we recommend the revised stop guidance?

Use a private disposable copy of real Satori material. The decision is whether
the proposed operator instructions accurately describe stopping a detached
batch. The owner decides whether to adopt the wording. Verify the premise
against the current stop/attempt lock and actual messages before commissioning
work. If there is no useful discrepancy, choose another observed operator
problem with the same evidence requirements; do not create a fake defect.

| Work | Inputs and permission | What the result establishes |
| --- | --- | --- |
| A. Produce concise stop guidance | Reviewed excerpt of the actual operator guide and explicit behavior contract. One draft. | Proposed wording, not proof of behavior. |
| B. Prepare a matching short help example | Separate, disclosed help target and same frozen contract. Preapprove at launch; run only after A passes named local text checks. | A second useful artifact. B does **not** receive A. |
| C. Prepare a troubleshooting note | Separate disclosed target for uncertain delivery. Eligible independently under the selected continuation policy. | Useful fallback if B cannot proceed. Not a substitute for B. |
| Local comparison | Read actual A/B draft bytes as data only. Compare required and prohibited phrases against the frozen contract. Retain each finding and both revision identities. | Structural agreement or a concrete mismatch. Not semantic correctness or proof the command works. |
| Owner boundary | Show the drafts alongside the exact stop/reservation behavior evidence and any contradictions. | Owner can keep, request changes or defer. Adoption and publication are separate. |

Use A, B, C in that priority order, with a live limit of two turns, separate
grants and the existing continue-on-text-mismatch policy. Check eligibility,
window and quota first. A pass should lead to B; a known text mismatch
should block B and allow C. Do not manufacture a live failure to exercise
both paths. A missing result, uncertain submission, expiry or stop request
must not be treated as a text mismatch. If both slots are spent, explain
why further work waits. Scope this release to a single bound run per
delegation; another launch requires explicit disclosure and a new allowance.
Never silently replenish an objective on reopen.

## Build order and completion conditions

### 1. Establish the baseline before building more UI

Prefer retained comparable runs. Run a useful baseline case only if grants and capacity
permit and a distinct useful task remains for the candidate. Otherwise mark
live behavior unverified. Record setup effort, corrections, prompts while
away, time and steps to recover the decision, and wrong or missing claims.
Compare with a short durable checklist over the same inputs and evidence.
Reuse the same outputs for the return comparison, not two paid experiments.
Record differences between replay and live execution. No owner stopwatch.

### 2. Bind intent and evidence to the actual run

Attach a small versioned objective record to an existing backlog: decision
question, success criteria, required artifact roles, acceptable evidence,
owner-only judgments and optional fallback. Keep it local; do not append
it to worker prompts implicitly. Show it in the launch preview and bind
its revision, schedule snapshot, selected policy, grants, deadlines and
attempt cap to the exact batch key. A mutable schedule name is not a run ID.
Use immutable launch facts plus existing receipts, not a second scheduler
or a competing budget ledger. Handle concurrent changes before dispatch.
Old schedules without an objective still work; do not invent past intent.

Done when two runs of the same named schedule can be distinguished after
restart, and changing a criterion cannot retroactively validate old work.

### 3. Make progression and the reason for stopping durable

Reuse work_schedule, backlog and work_batch selection. Record why a step
ran, was skipped, or stopped where the controller makes that decision.
Persist bounded reason codes and relevant identities, not just terminal
messages. Cover foreground and detached paths. Reconcile claims with
reservations, results, stop markers and deadlines. A crash between records
must yield an explicit uncertainty, never guessed completion or a retry.
A confirmed live controller is not proof a model is generating output.

Keep ordering, data transfer and permission separate:

- An ordering edge controls eligibility. It conveys no content.
- A local comparison may consume the actual approved-scope artifacts without
  running them. Reuse text rules and review pins. Compare measured findings
  across the required roles, label stale findings, and report missing inputs.
  Do not hard-code this field case's phrases or filenames in the engine.
- A worker needing the actual parent text must use the existing kept-input
  flow after owner review. Offer that action from the returned draft. Show
  the exact frozen reference, destination and new grant required. Test that
  changed references prevent disclosure. No automatic future-draft forwarding.
- A relevant unexpected finding can be retained as a separate lead with its
  source. It cannot change the objective or consume an attempt by itself.

Done when eligible B or C advances without an intervening prompt, the local
comparison actually reads A and B when available, and an unavailable B is
reported as missing rather than silently replaced with C.

### 4. Return one actionable handoff

Extract the validated progress reader from work_batch for reuse by the
existing workspace. Resolve the selected run, not all jobs with similar
names. Show the decision first, then evidence per criterion, unresolved
claims, work still possible without intervention, spent and remaining
allowance, and the smallest next action. Explain whether remaining slots
are usable, expired or stranded. Keep progress, evidence, owner preference
and execution authority distinct. Derive this summary locally.

From the backlog, open the exact diff, evidence or existing intervention,
inspect an interruption, request a stop before the next reservation, or
preview a permitted continuation. Revalidate identity before acting. Return
to the same run and refresh. Show what keeping a draft unlocks and what it
does not authorize. Preserve manual refresh; add live watch or more filters
only if the baseline shows they solve a specific missed decision.

Done when a fresh process with the store alone can explain why work stopped,
what would happen if left alone, and which decision still belongs to the owner.

### 5. Deliver and evaluate the complete loop

Exercise the integrated candidate with real useful work where permitted.
Use a new useful task or unresolved follow-up, not a duplicate submission
of a spent assignment. Retain the actual artifacts for the owner. Verify
behavior separately with trusted existing checks on the exact source;
never execute an inferred proposal under a text-only grant. Use offline
peers for failure cases. Run relevant regressions, update operator docs,
install the verified candidate once and report implementation and field
validation separately. If required access or quota is unavailable, finish
safe work and mark the live gate pending. Do not label it field-proven.

## Release decision

- **Progress:** At least one real eligible follow-on advances without a
  prompt. A useful artifact and its exact evidence survive a fresh session.
  The owner can distinguish a blocked requirement from a successful fallback.
- **Correctness:** A second session identifies the same evidence, remaining
  authority and next action. Change one fact (revision, stop or deadline):
  only the affected conclusions change. No stale acceptance, duplicate
  reservation, implicit retry or disclosure. Exercise overlapping runs,
  crash after reservation, malformed records and a competing stop offline.
- **Attention:** Aim for the correct decision within two minutes of return.
  Compare setup + correction + reconstruction effort against the checklist.
  Report measured operator effort separately from automated timings. If the
  checklist is cheaper and equally reliable, simplify instead of adding UI.
- **Honesty:** Record what actually advanced, what remained unverified and
  what required a person. A single case establishes feasibility, not general
  autonomy, scientific validity or cross-provider continuity.

These are internal engineering checkpoints, not separate approval requests.
Pause only for a genuine owner judgment, blocked access, or a change to
authority or material risk. Keep ordinary grants and resource limits intact.
