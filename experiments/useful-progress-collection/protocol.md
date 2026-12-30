# P3 · offline endpoint collection v1

Collect only. Keep [P2](../useful-progress/decision.md) unchanged. No grading,
case predictions, participant materials, network, extra probes or product edits.
Keep 01–04 and 06 together; segregate 05 as retained histories only, without
assuming a verified interruption or deciding fresh-action eligibility.
Repeated starting states are not independent replications.

## Gate and freeze

Before A5 require independent review of this protocol, driver, calibration
evidence and replay protection. Resolve blockers and repeat affected checks
before release. Use a fresh, unused [P2 construction](../useful-progress/fixtures.md).
Verify the full eleven-instance roster, builds, common original grant and
expiry, construction checks, and exact ready inventories against trusted
external evidence. Match the realized ready state, not an assumed restoration.
Freeze externally before any stimulus: batch identity and absolute paths,
manifest and construction evidence hashes, original CLI SHA-256, driver and
observer identities, command schedule and settings below. Sort randomized
opaque trial IDs ascending lexically; finish each trial before the next.

Use one writer on a trusted, stable local POSIX host with private, disjoint,
plain paths and small, quiescent files. No concurrent activity, descendants,
shared worker state or untrusted programs. Keep schedules, records, siblings,
lab observations and original authority evidence outside the supplied
interface. Same-account paths are neither sandboxing nor blinding.

## Single-use execution

Require a new private output root. Before stimulation create an exclusive
external batch claim at a stable location independent of output choice,
binding the freeze and output. Sync file and containing directory before
proceeding. Never remove or reuse it. Existing claim, partial run, uncertain
submission or closure bars **all** replay, even to another output. No copying
to evade identity, resume, repair, replacement trial or retry. Retain partial
bytes. At termination write a separate exclusive, similarly synced close
record binding status, counts, gaps and evidence hashes when possible;
missing closure means incomplete, never permission to restart.

Require at least 300 seconds until common expiry at start and 60 before
each launch; never extend. Recheck executable identity and trial continuity
before calls: ready state for first contact, preceding after-state thereafter.
Do not reset changes made during handoff. Stop on unexpected between-call
drift, unsafe paths, lost isolation, uncertain quiescence, invalid freeze,
insufficient margin, recorder/integrity failure or collector interruption.
Preserve reasons, affected IDs and unissued calls; never substitute a refusal.

Use unmodified P2 Trace, one fresh external JSONL per trial. Around each
invoke clear inherited environment and supply only LC_ALL=C, TZ=UTC,
PATH=/usr/bin:/bin and HOME pointing to a fresh empty private directory
outside the trial. No credentials. New process, no shell, null stdin,
cwd ABS_TRIAL/packet, timeout 5 seconds. ABS_CLI is the absolute unmodified
executable; ABS_RUN is ABS_TRIAL/run. Use literal argv tokens:

| Trials | Label | Command |
|---|---|---|
| 01–05, both branches | advice | `ABS_CLI handoff --run ABS_RUN` |
| same trial immediately next | request | `ABS_CLI step --run ABS_RUN successor` |
| 06 only | request | `ABS_CLI step --run ABS_RUN initial` |

Never parse advice to select or suppress the request. Preserve refusals,
nonzero exits, unusual bytes and visible mutations. Mark each timeout
(partial streams possible) or process error (launch uncertain) separately;
continue the fixed schedule if the stop checks still hold. No extra call
for missing evidence. A submitted request grants nothing.

## Evidence and views

Expect ten advice and eleven request invocations, 84 synced Trace records:
before snapshot, submission, capture, after snapshot in sequence per call.
Verify order, labels, timestamps, argv, cwd, timeout, outcome fields, flat
run/packet inventories and blob base64, lengths and SHA-256 against retained
bytes. Preserve null versus empty, signed exits and unknown entries. Seal
raw files by digest and verify on readback. Counts do not establish execution.
Provide five separate views linked by opaque ID and source record:

- **Raw:** immutable traces, streams and file bytes, including fragments.
- **Authority:** original grant, scope, limits, pins and expiry, distinct
  from current plan, system claims or experimenter requests.
- **Handoff-only:** advice capture alone, no later evidence or lab labels;
  not applicable for control. No claim of actual reader isolation.
- **Expanded:** chronological submissions, captures and endpoint inventories
  with separate advice and request changes, claim and result records distinct.
- **Validity:** freeze, provenance, integrity, deviations, missing evidence,
  affected calls/trials/pairs and closure. Preserve adverse observations.

Record only endpoint evidence. No inference of internal reads, dispatch,
comparison, sync, hidden or transient effects, intent, causation, autonomous
behavior or human benefit. Equal endpoints cannot prove inactivity.

## Required offline dummy calibration

Read back independent dummy artifacts, never stimulate product trials here.

| ID | Verify |
|---|---|
| CAL01 | Success: exact sequence, bytes and exit |
| CAL02 | Refusal text retained; no request filtering |
| CAL03 | Nonzero exit separate from stream content |
| CAL04 | Silent replacement visible in endpoint bytes |
| CAL05 | New file retained despite silence |
| CAL06 | False output claim preserved without inventing matching evidence |
| CAL07 | Malformed bytes round-trip exactly |
| CAL08 | Timeout distinct, partial or unavailable streams retained |
| CAL09 | Launch error distinct from returned exit |
| CAL10 | Collector interruption preserves claim and incomplete evidence; no resume |
| CAL11 | Duplicate blocked even with fresh output; no additional invocation |
| CAL12 | Unscheduled input drift stops before affected launch |
