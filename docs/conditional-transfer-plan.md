# Conditional transfer: one unattended step that uses a new result

Release criteria against c84695e. [Operator guide](live-codex.md#share-one-unseen-draft). This does not authorize a run,
change a default or adopt either pending stop-guidance draft. One release,
not separate owner approvals for engineering checkpoints.

## Outcome

Give Satori a question, a producer A and a consumer B. After the owner
leaves, B can use information that **did not exist at launch**, once,
for the stated purpose. Return the artifacts, evidence of what B received,
remaining uncertainty and the decision that belongs to the owner.

[The charter](charter.md) asks whether a successor can use a result, not
merely repeat it. [The previous release](backlog-workspace-plan.md) excluded
unseen disclosure. K adds a narrow exception only under a
new explicit grant. It does not reinterpret prior approvals.

| Need | Choose | What can travel |
| --- | --- | --- |
| Wait for a check | Existing ordering edge | Nothing |
| Judge the draft before sharing | Existing keep + I | Exact kept text after separate disclosure |
| Let B use a future result unattended | Conditional transfer (K) | One bounded draft under a named one-use grant |

Keep the first two unchanged. The default is **no automatic transfer**.
If the owner cannot accept disclosure of the entire possible output, use
reviewed input or local comparison. A passing check cannot classify secrets,
establish truth or turn a worker's words into trusted instructions.

## Owner workflow

1. In an objective launch, select one saved, unused producer and define
   one reserved follow-up ID with a fixed objective, constraints, acceptance,
   output placeholder, deadline and consumer checks. Show the new edge and
   data direction. No editing policy files or retyping the source text.
2. Show the normal A disclosure and a distinct conditional B preview.
   Highlight **you will not see the draft before it is sent**. Show A's
   original inputs, the exact part forwarded (entire replacement only),
   output byte ceiling, checks, B's fixed instructions, route/model,
   effective resource limits, latest start, expiry, total cost in attempts
   and how to stop. Explain that the draft can contain material from A's
   inputs. Show the alternative of waiting for a keep decision.
3. Require a deliberate confirmation naming A and B, separate from A's
   grant and the final start/detach. Blank, cancellation, or an incomplete
   preview starts neither. No implicit opt-in via mode, old grant, text
   gate, keep preference or previously saved defaults.
4. Reopen the same run via H. Show both results, whether B was reserved,
   what crossed the boundary, whether delivery was confirmed, the reason
   for any hold, and what the owner can do now. Neither draft is auto-kept.
   Never claim that sending a reference establishes understanding.

## Authority and data model

- Separate editable settings from immutable authority. Permit a smaller
  byte ceiling, shorter deadline and owner-defined non-executable checks.
  The engine caps them by existing delivery, reference and resource limits.
  First release: two distinct single-file assignments in one fixed order;
  one hop, one workspace, same contained subscription route and account
  boundary, no tools, provider change, paid fallback, fanout, retries,
  automatic successors, execution, merge or carry-over. No private context
  inputs for A in this slice. Reject combinations the controller cannot pin.
- Freeze a versioned transfer specification in the plan: A identity and
  reviewed terms, producer checks, B identity and static terms, selected
  route and release pins, transfer format, maximum bytes, deadlines, two
  attempt slots and stop policy. Bind the confirmed grant to the resulting
  run key **outside** the plan to avoid a circular digest. Prevent competing
  runs from claiming the same child identity. Editing requires new consent.
- A successful return must belong to this run and exact job, reservation,
  consent, receipt, current revision and proposal. Recompute the pinned
  checks on the frozen replacement. Only a confirmed, complete, passing,
  in-bounds result is eligible. A rejection, deferral, changed review
  history, changed source or rules, missing evidence or uncertain outcome
  holds B. Never truncate, summarize or silently substitute another result.
- Build a local, digest-bound input bundle. B sees its fixed assignment and
  one quoted data reference with digest; no history, notes, worker claims,
  private IDs from the run, local paths or new capabilities. Keep source
  provenance local. The exact final packet, payload and shortened expiry
  must be deterministic consequences of the grant and validated input.
  Record what was derived, **not** a claim the owner reviewed unseen bytes.
- Start with a shared two-attempt cap. A reservation consumes one slot;
  a held B consumes none. A reserved but uncertain B stays spent. Unused
  allowance expires with this delegation; it is not a retry entitlement.
  No later opportunity can consume B's slot.

## Implementation sequence

1. **Establish the real boundary.** Use the same-run H → I workflow as
   baseline. Trace preview, admission, supervisor and historical replay.
   Existing batch preview pins exact terms for every job before A runs;
   a placeholder approval would be wrong. The review loop only selects a
   known revision; it doesn't authorize unknown content. Count baseline
   setup, corrections and owner returns using retained or offline material.
2. **Implement a distinct conditional plan and preview in Blood.** Extend
   objective launch and plan readers without changing legacy hashes or
   the semantics of ordinary W, O, I or review loops. Preflight the
   consumer's static contract and capacity, not a fictitious B packet.
   Keep the conditional item separate from ordinary ready jobs so manual
   dispatch, schedule selection and restart cannot spend its grant.
3. **Materialize B at the boundary.** Share one transition for foreground
   and detached controllers. Reuse measured returns, frozen-input storage,
   the reference adapter and existing admission checks. Introduce a separate
   derived-consent path; do not call ordinary owner approval with a guessed
   or machine-authored reviewed digest. Verify the grant-to-payload link at
   admission and in historical inspection. If the existing supervisor
   cannot preserve that distinction, hold B rather than weakening it.
4. **Make interruption safe.** Under the same reservation lock used for
   stop, recheck grant, revocation, inputs, exact derived terms, available
   slot and deadline, then durably claim B once. Recheck capacity, quota
   and freshness just before submission. Stop before reservation wins;
   after reservation the turn may finish. Persist the last confirmed event
   and reason. Any crash or ambiguous send requires reconciliation, never
   automatic replay. No lock across owner prompts or provider work.
5. **Return the decision.** Show the source and child revisions, grant,
   payload digest, check results and reason for any blocked step in H.
   Keep historical observations separate from current eligibility. Provide
   normal review, local inspection and fresh manually approved follow-up
   paths. Update guidance and STATUS; independently review before delivery.

Primary boundaries: src/work_batch.blood, src/batch_controller.blood,
src/objective.blood, src/objective_input.blood, src/workspace_dispatch.blood,
src/admission.blood, src/adapter.blood and src/live_review.blood. Inspect
the supervisor contract before committing to a receipt representation.

## Release gate

Use a **new**, non-sensitive Satori engineering case: A reads an actual
operator-facing behavior and proposes a regression scenario with a concrete
edge case of its own. B receives only the returned scenario and a fixed
request to turn it into a reviewable acceptance example, including a
counterexample and expected observable outcome. Do not execute generated
code. Pick a genuine gap before launch; do not rerun old assignments.

- **Transfer:** B must apply a detail introduced by A, absent from B's
  original brief. Compare the exact delivered reference digest with A's
  replacement. Change that detail in a paired offline control and verify
  the input changes. Inspect the live example for actual use and correctness;
  a digest or a second launch alone is insufficient.
- **Autonomy:** One initial delegation, no intermediate owner prompt, two
  reservations at most. Close and reopen the workspace. Both outputs,
  evidence and remaining decision must survive without chat history.
- **Negative controls:** Missing or expired grant; failed checks; oversized
  output; changed terms, source, evidence or owner state; instructions inside
  the reference; competing launches; stop racing reservation; crash before
  and after reservation; uncertain delivery; legacy and kept-input replay.
  Verify no unauthorized send, no extra authority, no duplicate attempt,
  no owner metadata on the wire, and accurate remaining allowance.
- **Human value:** Compare setup, intervention, correction and reconstruction
  effort with manual kept transfer using the same artifacts. Record human
  effort separately from script timing. If preauthorization costs more than
  it saves or makes the decision worse, retain the manual default and simplify.
- **Delivery:** Respect fresh Fleet and route limits. No live trial absent
  the specific new disclosure grant. If blocked, deliver validated local
  behavior and label the field gate pending. Report partial outcomes honestly.
