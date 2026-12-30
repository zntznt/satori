# Decision before 5D.5: one included-only coding assignment

**Approved 2026-12-29 for offline implementation.** The [current live gate](coding-launch.md#release-boundary)
remains closed. No provider, model, packet, disclosure or live run is authorized.
Keep existing milestone numbers: 5D.5 is the conditional live pilot. Work on
the [5E owner handoff](worker-dispatch.md) can proceed with manual input.

## Scope update · 5D.5A

The decision below defines **v2**, unchanged. The separate
[v3 owner-attested policy](worker-dispatch.md#owner-attested-codex-review-5d5a)
accepts an explicit owner assertion in place of v2's immutable control
for a supervised Codex assignment. Both are opt-in, offline only.
Neither grants live permission or changes strict v1.

## Owner decision

A completed, valid proposal may be available for private human review
without an independent per-turn usage receipt **if Satori can first establish
that the exact route cannot incur extra spend**. This applies to one
explicitly approved subscription coding assignment only. Keep strict settlement
as the default for all other routes, existing jobs and export trials.

The [comparison](subscription-findings.md) found no qualifying receipt on
either personal subscription route. This policy changes what missing
accounting evidence prevents. It does not turn missing evidence into proof.

## Approved rules

1. **Before launch:** bind the policy version, route, model, packet, deadline
   and one submission to the owner's reviewed consent. Require enforceable
   included-only use for the duration, no credit draw, overages, reload or
   alternate billing. A balance, a quota snapshot or reload off alone is
   insufficient. Unknown or mutable without enforceable bounds means stop.
   Retain provider eligibility, current shared quota and capacity checks,
   isolation, cancellation and bounded termination. Recheck before send.
2. **At submission:** persist the reservation first. It permanently spends
   one local allowance, not a known number of provider calls or tokens.
   No automatic retry, fallback, refund or relaunch. Preserve separate
   process, delivery, usage and review records across restarts.
3. **On return:** distinguish the following cases. Never let an answer
   certify its own usage, or a usage record certify the answer.

| Last reliable evidence | Review | Further autonomous work on this route |
| --- | --- | --- |
| Admission fails | No submission; report the failed check | Block |
| Launch reserved, no turn | No proposal; inspect process, never relaunch | Stop |
| Delivery or shutdown uncertain | Withhold; preserve evidence | Stop for owner review |
| Confirmed completion, valid current proposal, usage reported or unknown | Retain once for private review; label accounting unresolved | Stop for owner review |
| Missing, invalid or stale proposal | Report worker failure separately from usage | Stop |
| Conflicting evidence or any billing doubt | Quarantine; surface conflict even after publication | Block pending investigation |
| Valid proposal and independent settlement | Normal private review | No further allowance under this grant |

Review grants no execution, verification or merge authority. An owner may
acknowledge uncertainty, not relabel it settled. Any future job needs fresh
authority and must respect outstanding holds. The tradeoff is incomplete
accounting and possibly lost capacity, never permission for extra spend.

## Delivery sequence

1. **Approved:** the exception is optional, never inferred. No grant is
   upgraded by this change.
2. **Implemented offline:** see the [commands](worker-dispatch.md#included-only-review).
   The fixed replay driver exercises the accounting exception using a
   synthetic route guarantee. Production still blocks all live submissions.
   The replay's prior-work observation is a fixture, not a shared route lock.
   A live controller must independently enforce both cross-job holds and
   the spending boundary before it can qualify.
3. **Next product demonstration:** take one real manual proposal.
   Start from a fresh process without chat history. Show objective, diff,
   base freshness, claimed versus verified results, usage uncertainty and
   next decision. Measure interventions and time against the manual path.
   Target under two minutes to identify the decision. Build only missing
   pieces. Keep opportunities separate from permission to pursue them.
4. **Pilot gate:** only consider 5D.5 after a specific route passes every
   remaining safeguard and the owner separately approves that exact run.
   Otherwise name the missing guarantee and continue manual work.
