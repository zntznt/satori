# I11-I — synthetic protocol and detector

Oracle recorded in expectations.md from contract + amendment before consulting results. Replay in this directory with adjacent base/ snapshot and guarded local command: `~/.local/bin/heavy python3 -B probes.py /absolute/qualify`. Omit binary for memory-only controls. No production or live interactions. Tests reuse only synthetic file generation and the detector under test; expected wire bytes come from the contract. A hold in this probe means reserved, bounded nonzero exit, no commit; not a restart proof.

## I11-I-F01 — causal ordering (detector gap, medium)

Claim: peer catches initialized/start before identity. Repro: probes.py early-single vs early-split, validation/check.py:174–190. Mock stream contains all three sends before HELLO. Expect rejection in both schedules. One read detected; first read ending at initialize missed, with no extra bytes left. Peer.begin checks only bytes it already buffered. Do not infer temporal ordering from a passing transcript. This is a deterministic unit counterexample, not a measured scheduling frequency or a demonstrated early send in Blood: adapter.blood:86–90 gates the remaining literals on a successful identity read. Negative identity cases can still catch an unconditional early sender across a suite. Disposition: narrow detector assurance.

## Detector catalogue

In-memory check_frame/exhaust: detected forbidden method substitution (never transmitted), number for boolean, duplicate key, wrong frame in slot, missing LF, oversize and trailing output. Reordered keys accepted (equivalent). Single vs split prequeued traffic as F01. CRLF and spaces accepted; see framing below.

## I11-I-F02 — compact framing (contract discrepancy, high under literal profile)

Claim: only compact JSON per LF can support qualification. Repro: spaced-input injects a single space after each colon of the otherwise exact reply; CRLF-input adds CR before its LF. Strict expectation: malformed → hold. Both missed: inspect returned qualified/current/none. The unmodified checker also accepts corresponding START mutations. adapter.blood:40–49 stops at LF and passes whitespace through to JSON; check.py:154–156 checks LF, size and decoded equality, not compactness. Consequence: current evidence outside the literal compact profile, not an unauthorized method or changed semantic property. Disposition: block strict compact conformance pending contract decision. CRLF alone is inconclusive as a normative defect if CR is allowed as JSON whitespace; both would be semantically equivalent under a whitespace-tolerant rule. No such explicit exception in the frozen wording.

## I11-I-F03 — cancellation and shutdown (scope limitation, medium)

Claim: cancellation at the publication fence prevents commit, not immediate silence. cancel-after-init creates cancelled after reading initialize, before supplying HELLO. As expected under controller.blood:31–34,55–59, initialized and thread/start still arrive, then hold. late-tail withholds EOF after valid frames for 100 ms: no stdout readiness or commit then, and a late byte forces hold. Disposition: retain narrow fence and EOF claims only. No continuously polled cancellation, atomicity, independent guardian, process-tree cleanup or unbounded liveness claim; driver must bound blocking reads. Finite sample, not proof against all timing races.

## Runtime catalogue and residuals

observations.txt records expected then actual for 28 sequential runs, with two additional inspect lines for F02. All observed output compared byte-for-byte through EOF. Wrong init ID or extra identity field detected with no later sends. Detected (hold): inconsistent ephemeral flags, both thread IDs t2, null isolation including escaped key, missing tier, escaped duplicate, nested unknown, invalid UTF-8, numeric bool, float ID, trailing JSON, wrong response ID, 16385 bytes, duplicate event, unexpected method and delayed tail. Both ephemeral false and a valid 16384-byte reply with nonempty instruction sources detected as contradictions; missing isolation alone unknown, combined with wrong effort contradicted. Equivalent positives: reversed order and escaped tier key; exact control passed. No arbitrary dispatcher observed; three literals only. No claim of exhaustive mutant coverage.

Aggregate protocol status loses which property failed (both-false and missing+wrong yield identical protocol states); sufficient for this decision, not independent diagnosis. A fixed t1 and asserted settings cannot prove response provenance, model-visible context, actual isolation, or absence of silent work. No live compatibility, authorization, or external effects tested.
