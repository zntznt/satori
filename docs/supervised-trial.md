# Supervised trial: evidence and release decision

**Offline verification passed. Live dispatch is on hold.** This is an
operator checklist for one synthetic export comparison, not a permit.
It supplements the [inference contract](inference.md) and
[supervisor instructions](supervisor.md). It adds no CLI enforcement.

## What can be trusted

1. **Interpret a result under the policy that produced it.** Preserve old
   ledgers unchanged. Without a matching record of the reviewed build and
   policy, label a result historical, policy unknown. Reading an old meter
   with a newer binary does not certify it under the new checks.
2. **Keep the reason separate from the meter.** The meter records reported
   usage and any corroborated observation. A null observation cannot tell
   a later reader whether the answer lacked support or execution was
   disqualified. Record the supervisor's short reason in the private handoff
   below. If it was lost, record unknown; never infer it from the exit code.
3. **Separate evidence of execution from authority.** A reserved dispatch
   consumes the local slot. A meter does not prove charges, and a missing
   meter does not prove non-delivery. Settlement binds the operator's
   evidence bytes, not their truth. No outcome reopens the slot or accepts
   the proposal on the owner's behalf.

The first matching completion freezes the answer and usage. A reroute
already read while waiting for acknowledgement can still withhold the
answer. The supervisor does not read ahead after both events. A supported
answer therefore means a checked observation with no observed veto, not
proof of an uninterrupted model route, one physical attempt or final cost.

## Before requesting a turn

Stop at the first unknown. Record the blocker and who can resolve it.
Do not send a prompt to discover whether settlement will be possible.

- **Evidence first.** Identify the operator and an independent provider
  record they can actually inspect. Establish how they will correlate the
  local dispatch, time window, thread and turn (when known) to delivery,
  usage and subscription or charge outcome, including after disconnect.
  Account-wide deltas alone are insufficient when other activity could
  explain them. If the record cannot distinguish this request, hold.
- **Scope and comparison.** Freeze the bundled synthetic packet, expected
  deterministic result and evaluation criteria before inference. Record
  the binary digest, policy revision, harness version and pinned model.
  No project data, other work type, substitute model or fallback.
- **Admission and isolation.** Verify the [supervisor checks](supervisor.md#before-dispatch),
  including both quota views, current shared limits, subscription-only
  routing, no paid fallback or automatic purchases, trusted server,
  isolated read-only workspace, denied tools and runtime bounds. Recheck
  immediately before dispatch. Do not change billing settings to qualify.
- **Authority and custody.** Require separate, explicit owner approval for
  one turn, with expiry and cancellation conditions. Only then create one
  fresh private ledger under one custodian. Never copy a permit or start
  another ledger for a retry. Check for unresolved prior work first.

## Private handoff

Start this record before dispatch, outside the repository and model
workspace. Keep it with the operator's protected records, not in the
machine-written ledger. Update it after interruption as well as success.
Use redacted references, not credentials, raw transcripts or account dumps.

| Question | Record |
| --- | --- |
| What was authorized? | Owner, custodian, packet, allowance, deadline, cancellation state and ledger reference. |
| What ran? | Build and policy identifiers, model and harness, admission evidence, time range, dispatch digest and available thread/turn IDs. |
| What survived? | Exit or interruption, ledger status, reported usage or unknown, supported observation or withholding reason, remaining authority. |
| What independently confirms it? | Provider evidence reference, correlation method, unresolved discrepancies, reviewer and settlement decision. |
| Was inference useful? | Deterministic baseline, extra supported information, corrections, elapsed time, usage and next owner decision. |

If delivery, route or cost remains ambiguous after reservation, leave the
dispatch unresolved and do not retry. Otherwise follow the
[settlement procedure](supervisor.md#settlement). A human must be able to
explain the outcome and next decision from the handoff without the chat.
Do not expand the pilot without independent settlement and demonstrated
value over the deterministic comparison.
