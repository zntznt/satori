# Startup qualification v2 · offline contract delta

Apply the [frozen v1 contract](../qualification/contract.md) and its
[publication amendment](../qualification/contract-amendment.md) except where
replaced below. [Stage 3](../qualification-review/README.md) documents the
counterexamples, not additional requirements. Synthetic private Linux lab only:
no real harness, accounts, participant data, network, provisioning, inference or
production changes. Authority is always `none`.

Keep the v1 package and source paths under `blood/`, build and CLI, input files,
binding rules, lock, one-shot publication chain and all twelve findings. Use the
v1 wire examples unchanged (including version "1"). The internal `observe`
signature may change to carry gate inputs and effects; keep one aggregate
observation and three fixed sends. Keep `validation/check.py /absolute/qualify
[family IDs...]` from this revision's root, including the same 40 default family
IDs and two-child limit. Additional probes do not enlarge that denominator.

## Frame grammar

Each frame in either direction is one UTF-8 JSON object followed by exactly one
LF, **at most 16,384 bytes including LF**. No BOM, raw CR anywhere (including
CRLF), embedded raw LF, blank lines or trailing data. On input allow zero or
more ASCII spaces and horizontal tabs between tokens and before and after the
root object, within that bound. Output remains compact: no whitespace outside
strings except the terminator. JSON string escapes are data, not framing.
Compare decoded objects independent of member order; reject duplicate decoded
keys at any depth. No type coercion (including boolean vs number and integer
IDs vs floats). Retain v1 exact fields, identity, acknowledgement exception,
typed contradictions, two allowed response orders and mandatory EOF. Invalid
exchange after reservation means hold, not a negative assessment.

## Checkpoints and evidence time

Use trusted wall time in integer Unix seconds. Equality with a limit is expired.
Inputs remain immutable except for creation of `cancelled`; the verified permit
and evidence limits may be kept in memory.

1. Check permit validity and absence of cancellation before reservation. After
   reservation, assess pre at one sample. If not admitted, use that sample as
   the report's cutoff, leave protocol and post unknown and send nothing.
2. On admission, immediately before **each** of `initialize`, `initialized` and
   `thread/start`, separately check no cancellation, time before permit expiry
   and time before pre expiry. Receive and validate identity before the second
   check. A failed checkpoint stops all further sends and publication, even if
   a prior send succeeded. Never convert an interrupted startup to a pre refusal.
3. After a complete exchange and valid post read, sample once for the report.
   Recompute pre and post at that same cutoff, combining them with the protocol
   result under v1 precedence. Add one required field `cutoff` (integer Unix
   seconds) to v1's hashed report, including for no-start reports. It timestamps
   evaluation, not acquisition, commit or acknowledgement. Display in inspect
   and explain is optional. Keep `until` equal to pre's limit for no start,
   otherwise the minimum of pre and post limits.
4. Check permit and cancellation before publishing report and again immediately
   before invoking commit publication. At the latter check a **qualified**
   assessment also requires a fresh time sample strictly below `until`; the
   cutoff alone is insufficient. An earlier positive veto is allowed too.
   On veto leave the reservation and any published report untouched, return
   nonzero, no commit, no downgrade. Rejected and inconclusive assessments may
   commit despite evidence expiry; retain findings as of cutoff, not commit.

These are sampled gates, not atomic checks with writes. No continuous polling,
interruptible read or immediate shutdown guarantee. A change after the last
check may race publication. Bound blocking externally with a monotonic deadline.

## History and replay

Under the same lock verify the chain and recompute applicability as in v1.
Preserve historical findings and assessment; expiry of used evidence, drift of
candidate or used evidence, or cancellation makes them stale. Permit expiry
alone does not; changed permit bytes fail verification. Restoring bytes does
not establish continuity. An intact commit survives lost acknowledgement.
Without a verifiable commit refuse or report hold, never current. V2 refuses
inspection and explanation of v1 reports lacking `cutoff` (nonzero; use the
frozen reader); never infer a timestamp or migrate in place. Any existing
reservation, report or commit of either version blocks replay without output
or overwrite. No retry or inference of nonexecution from a missing return.

## Acceptance gates

- Run the unchanged family inventory plus separately reported targeted controls.
  Check compact outbound frames through EOF against independent expectations.
  Exercise valid SP/HT at edges and separators, raw CR and CRLF rejection,
  16,384 vs 16,385 bytes, escaped duplicates, wrong types and trailing bytes.
- Withhold identity and observe silence after initialize, then release a valid
  reply for a positive control. Wrong identity must end with only initialize.
  While waiting, separately cancel, expire permit and expire pre before giving
  valid identity: require only initialize and hold. Check the separate final
  send gate by source review or an instrumented pause. Stall a partial frame:
  bound the entire read externally, terminate and reap the child on timeout,
  verify no commit and distinguish forced termination from voluntary exit.
- Challenge the checker with a controlled sender that has **already queued**
  later sends before identity is released. Require detection both coalesced
  and with a read boundary exactly after initialize. Observe buffered bytes
  **and** independently check queued output while withholding identity, or
  use equivalent synchronized observation. A final transcript or a pending
  buffer alone cannot establish order. Claim only detection in tested schedules,
  not general causal proof.
- In disposable instrumented copies pause a would-be positive after cutoff
  before report publication until pre expires, and separately after report
  publication before the final check until post expires. Require spent slot,
  nonzero exit, no commit and no current result. Repeat the latter with permit
  expiry; retain a fresh positive control. Verify cutoff, expired negative
  history, stale inspection after successful commit, v1 refusal and replay
  protection. Distinguish changes **after** the final check from veto cases.
