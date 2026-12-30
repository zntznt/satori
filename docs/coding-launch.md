# 5D.3C–E: supervise one coding turn

**Implementation plan, not a permit.** Build a runnable offline supervisor
first. A live run is a separate 5D.5 decision. Keep the production
`live_admission_not_connected` hold. No provider calls, credentials, plan
changes, model substitution or source transfer are required to implement
or test this plan.

## First change set: 5D.3C — stop between setup and send

**Implemented offline.** The separate test driver pins its own executable
as both supervisor and stand-in harness. It uses synthetic admission
observations and a local pipe peer. Production cannot invoke the replay.
The job lock is released for setup, then reacquired for the final check
and durable reservation. The lock is released before pipe writes. A fresh `work dispatch-status` reports
`setup_only` or `turn_reserved` from the offline records. These indicate
the furthest reservation, not a running process or confirmed delivery.
The simulated proposal stays outside the inbox. The Blood parent now enforces
the deadline across blocked reads and writes (5D.3D). Live isolation,
termination and settlement are still unproven.

1. **Freeze a launch specification.** Pin the reviewed packet and payload,
   policy and instruction/schema digests, model, exact native harness and
   supervisor, deadline, one turn, 80-second overall limit and 4096-byte
   answer limit. Reuse 5D.3A terms, not its offline consent as live
   permission. Keep the admission decision and evidence in owner storage.
2. **Check before opening a transport.** Require fresh owner permission
   for the exact route and disclosure, trusted binary and effective config,
   a clean controlled workspace, no ambient hooks or owner-ledger access,
   current Fleet windows and machine capacity, a subscription-only route
   with no paid fallback or automatic purchases, and an independent way to
   reconcile this specific request. For live use, unknown means stop before
   process creation. Never use a model request to discover eligibility.
3. **Open an empty session.** In tests use a fixed local peer only. Permit
   initialization, isolated thread setup and account/limit checks without
   sending assignment bytes. Return a session handle and bounded facts,
   not permission to send. A successful handshake proves neither process
   isolation nor billing eligibility.
4. **Check again before sending.** Under the job lock revalidate the
   reviewed bytes, owner permission, deadline, cancellation, actual model,
   account route, both live quota views, current shared budget, isolation
   and prior reservations. Reject stale or conflicting evidence. Keep the
   live connection bound to the checked session; no reconnect or fallback.
5. **Commit before sending.** Publish and sync a one-use turn reservation
   bound to the launch, thread and exact payload. Recheck cancellation and
   time, then send at most one turn on that connection. An I/O error or
   crash after reservation never restores the turn.

**Offline proof:** exercise the separate test driver and interactive
peer in `tests/codex_adapter.py`. Include a peer that waits at the boundary
while the test changes an input or cancels the job. Assert zero peer starts
on preflight denial, zero assignment bytes and zero turns on a denied
session, and exactly one matching request after a durable reservation on
success. Kill the supervisor on either side of the reservation and show
that a fresh reader distinguishes the two. Production dispatch must still
return blocked without creating a claim. No operator-supplied JSON or test
flag may open the production route.

## 5D.3D — bounded process supervision

**Implemented for a fixed Linux offline worker.** The Blood supervisor
leases the launch record and starts its own executable in a separate
process group with an empty environment. That child is the trusted protocol
adapter, not a provider client. It uses the private job directory and must
access the ledger. The disposable local test peer supplies synthetic replies
over inherited pipes. This is not a sandbox for arbitrary programs.

Only the test package declares the Linux parent-death calls. The child
arms SIGKILL on parent death and checks its parent again before setup.
The supervisor polls every 20 ms, reserves the final 500 ms of the
monotonic budget for cleanup, and requests TERM then KILL after 120 ms
if needed. Wall-clock expiry or cancellation also initiates shutdown.
These are user-space bounds, not guarantees against stalled filesystem
operations or uninterruptible kernel waits. A lost lease without a valid
completion means inspect, never launch again.

`coding-completion.json` links the launch, any turn reservation and the
accepted simulated reply receipt. That receipt binds reported usage and
the private proposal. Completion is not settlement. No automatic return
is copied out of the ledger; collection never starts a process.

Reuse the reservation/lease split in `src/native.blood`, but keep coding
records distinct from fixture completion and export permits. One owner
job, one process launch, one possible turn. A process start is not a turn.

- Pin the transport executable and arguments. No shell commands from a
  packet. Allowlist environment and configuration. Keep credentials with
  the trusted transport, not the worker. Do not copy the export launcher's
  inherited HOME/PATH assumptions. If the boundary cannot be demonstrated,
  report the missing property and keep live startup disabled.
- Reserve launch under the exclusive job lock before spawn. Hold a separate
  supervisor lease and release the job lock during blocking I/O. Status and
  cancellation must be responsive even if the peer never answers.
- Use one monotonic time budget including startup and shutdown, also
  respecting wall-clock expiry. Bound frame sizes/counts and diagnostics.
  Stop the owned process group, escalate after a bounded grace period and
  reap it. Never kill by a stale PID. An uncertain stop requires inspection.
- Preserve separate immutable records for launch, turn, completion and
  settlement. Link each to its predecessor. Log only bounded identifiers,
  times, digests, reason codes and reported usage, not raw protocol traces,
  secrets or reasoning. Keep any returned proposal private and separate.
- Reuse `work dispatch-status`, `work cancel` and `work collect`.
  Report the last confirmed stage, process and turn allowances separately,
  remaining uncertainty and the next permissible action. Repeated dispatch
  must never launch again. Collection must not initiate inference.

**Exit tests:** two competing dispatchers, blocked startup, hung reader,
deadline during setup, cancellation before and after send, orphaned child,
dropped connection, oversized or conflicting answer and changed packet.
Check process cleanup and persistent evidence, not just exit codes.

## 5D.3E — settlement independent of the answer

**Strict v1 remains the default.** The [approved v2 exception](subscription-policy-proposal.md)
permits private review of a valid, confirmed return under demonstrated
included-only controls without per-turn settlement. The strict table
below still governs v1. Neither policy enables live dispatch. See also the v3 boundary below.

**Implemented offline.** The test peer hashes the emitted request line
and supplies its own reference, turn and token total. This is a replay
of the reconciliation contract, not an independent provider signal. No
production command accepts a witness. The disposable Linux test driver
alone supports these operations:

- `simulate-settlement JOB WITNESS` checks a bounded local peer record
  against the launch, turn reservation, request digest, thread and
  completion. The observation must be at or after completion and at most
  30 seconds old on first recording. Exact replay is idempotent. A valid
  contradictory report creates a permanent dispute and preserves the
  first reference. Stale or unrelated inputs are refused, not recorded.
- Under v1, `simulate-collect JOB` requires undisputed simulated settlement **and**
  a valid completed proposal against the current base. It writes a review
  intent, retains one proposal in the private inbox and records a receipt.
  Repeating it after interruption finishes the same intent without replacing
  a published proposal. Receipt or inbox drift blocks collection. No
  verification authority, new launch or new turn follows.

The production status reader distinguishes `no_turn`, `unknown`, `reported`,
`conflict` and `simulated`. A null reported token count is not zero.
A failed worker can have simulated usage without any collectible proposal.
Missing or damaged answers do not erase usage evidence. An unresolved
supervisor loss remains an inspection case, never a reason to resubmit.

**Still required for live work:** specify the evidence source before granting a live launch. It must be
possible to distinguish this turn from other subscription activity, even
after a disconnect. Record how the owner can correlate a redacted provider
reference with the launch, time window, thread and turn when available.
Total account deltas, a successful exit, model assertions and token counts
alone do not prove a charge or absence of one.

| Last reliable fact | Report and next action |
| --- | --- |
| Preflight denied | No launch. Name the missing evidence. |
| Launch reserved, no turn reservation | Launch spent. Inspect process state; no automatic restart. |
| Turn reserved, delivery or usage unclear | Turn spent. Withhold return; reconcile, never resend. |
| Completed with usage but no independent confirmation | Report usage as reported only. Keep settlement pending. |
| Independent evidence contradicts records | Hold, preserve both references, request owner review. |
| Settled, invalid or missing proposal | Report worker failure separately from spend. No retry. |
| Settled, valid proposal | Collect once into the existing private review inbox. Verification still needs separate approval. |

Settlement never creates another allowance. Test replay, conflicting
settlement, interrupted publication, unknown usage and stale evidence.
A successful offline replay must be labeled simulated, not independently
settled provider usage.

## Release boundary

**5D.4:** [Passed offline](coding-validation.md). To repeat, exercise the integrated launcher against the local peer. Compare
actual emitted frames with the reviewed assignment, prove no side effects
on refusal, and recover status from a fresh process. Run existing supervisor,
dispatch, admission, adapter and verification regressions under native locks.

**5D.5A:** [owner-attested Codex review](worker-dispatch.md#owner-attested-codex-review-5d5a)
is implemented for offline rehearsal. Unlike v2, v3 relies on the owner's
statement about extra charges. It is not provider evidence.

**5D.5B:** The [connection check](worker-dispatch.md#codex-connection-check-5d5b)
can contact a real Codex app-server. It cannot submit a turn, consume a
coding approval, establish isolation of the server itself or clear a hold.

**Live 5D.5 dispatch remains closed.** Require a verified subscription route, current
Fleet and provider limits, cross-job holds, isolation, bounded termination
and explicit new approval for the exact live assignment. Strict settlement
remains the default. The alternatives are enforced included-only use (v2)
or a supervised Codex-only exception (v3) with fresh owner attestation,
no credits, reload or billing fallback and no automatic continuation.
Never promote offline consent or substitute a provider. Manual collection
and the deterministic fixture remain independently useful.

See [current commands](worker-dispatch.md#review-coding-consent-and-admission)
and [supervised trial restrictions](supervised-trial.md). This plan does
not change either policy.
