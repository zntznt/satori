# Wave 4A Stage 3 · independent review · 2026-12-28

**Recommendation: repair the offline qualification contract and checker before advancing.** Keep the one-shot ledger. A decision about a historical observation, its present applicability and authority to act are different. No case supplied authority. Do not authorize real startup, provisioning, account reads, inference or spending on these results.

Four reviewers worked independently from matching copies of the [Stage 2 contract](../qualification/contract.md) and [amendment](../qualification/contract-amendment.md), forming expectations before consulting prior results. Neither shared code nor the contract was changed. This is an evidence package, not a new specification.

## Assurance matrix

| Claim | Evidence | Disposition |
|---|---|---|
| H1 · Only sufficient local evidence qualifies | [H](h/report.md) 95/95 oracle comparisons: 15 qualified, 19 rejected, 39 inconclusive, 22 hold/refusal. [Observations](h/observations.txt). | Supported for tested assertions at sampling, not real provenance or freshness through publication. |
| H2 · Adapter stays within startup | [I](i/report.md) 26/28 runtime expectations; two literal framing discrepancies. Only three allowed outbound methods observed. [Observations](i/observations.txt). | Narrow outbound claim supported. Strict framing and immediate cancellation not established. |
| H3 · Recovery conserves the spent slot | [J](j/report.md) 22 SIGKILL stops and 10 other scenarios, including expiry and cancellation. [Matrix](j/matrix.txt). | Supported for one stable directory on this host after process death. Not physical durability, global deduplication, evidence of nonexecution or proof of cleanup. |
| H4 · The checker detects consequential deviations | I's detector mutations plus a separate compiled [mutant](integration/mutant.py) removing the model check: QP01 passed, QP03 **correctly failed** on qualified instead of rejected. | Partial. Split reads hid a premature synthetic send. No general detection rate inferred. |
| H5 · Real observations are obtainable | [K](k/report.md) maps all 12 requirements and compares enforcement alternatives. Public documentation and reasoning only. | Unproven. External provenance, lifecycle custody and enforceable included-only usage remain prerequisites. |

The denominators answer different questions. Do not combine them or add them to Stage 2's 40 families.

## Consolidated findings and six intersections

1. **H × I — high for strict conformance, I-F02; medium diagnostic limitation, H-F04.** Whitespace after a colon or CR before LF both led to qualified/current. These inputs changed no typed value. The literal compact requirement is not enforced; CR is ambiguous if JSON whitespace is allowed. Even the baseline timing script preloads noncompact JSON. Separately, different typed mismatches collapse to the same protocol status. Retain the status for decisions, not attribution.
2. **H × J — medium, H-F02/J-F01.** Pre expired before report link, or post expired before commit. Both runs finished qualified with twelve satisfied findings; both immediately inspected stale. Permit expiry at the latter checkpoint prevented commit. Age is sampled before serialization, not revisited at the final eligibility check. This is **not** a demonstrated stale-to-current bypass.
3. **H × K — high for deployment, H-F01/F03/F05 and K-F01.** Binding exact bytes catches drift, not what an identifier denotes between inspections. Restored bytes can appear current again. Source names do not authenticate observers. Scripted post facts can predate the entire attempt.
4. **I × J — detector gap and cancellation scope, I-F01/F03, J-F02.** Prequeued synthetic output failed when coalesced but passed when split after initialize. That is a checker counterexample, not an observed premature Blood send. Cancellation while waiting for identity still allowed initialized and thread/start, then prevented commit. Cancellation after the last commit check could leave qualified/stale. A missing return is never a retry grant.
5. **I × K — high for deployment, K-F02/F03.** The [tagged protocol](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/README.md#isolated-dynamic-tools-experimental) retains managed hooks. A declaration does not prove context exclusion. [Account snapshots](https://learn.chatgpt.com/docs/app-server) are not evidence of a reserved allowance. [The rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) describes possible automatic consumption of existing credits. No account was inspected. Included-only enforcement remains an external blocker for potentially billable work.
6. **J × K — high for deployment, K-F04.** EOF and a surviving commit do not show that descendants ended. An independent guardian must retain custody and record cleanup even if the controller dies. Unconfirmed cleanup means quarantine, not reuse.

## Trust model

Today the steward controls the directory, all input bytes, asserted sources and simulated teardown. Trust also extends to the OS clock, filesystem and cooperative locking. The checker sees a pipe, not the provider's internal state. Separate future responsibilities: the host enforces reachable resources, a wire witness records declarations, a guardian owns lifetime and cleanup, an account authority establishes entitlements, and the verifier assesses evidence without granting work. See [K's diagram and alternatives](k/report.md). A larger VM cannot supply a missing provider guarantee.

## Proposed repair order — not implemented

1. Specify the wire grammar explicitly. Prefer a single UTF-8 object, LF terminator, bounded horizontal whitespace between tokens, no raw CR; keep output compact. Retain strict duplicate, type, frame and EOF checks. Decide and version this before changing test expectations. Add fixtures shared by the timing driver and conformance tests without sharing the oracle.
2. Define the assessment timestamp and final publication check. Record the observation cutoff. Withhold a positive commit on evidence expiry at the last check; still recompute applicability on inspection. Do not promise an atomic wall-clock check and write. Repeat both expiry gates and the permit control.
3. Define cancellation per outbound operation. Recheck before thread/start after waiting for identity; bound stalls externally. Test withheld and negative identity, split reads and a controlled early sender. Demand an independent ordering observation or narrow the claim; a pending-buffer check alone cannot establish causality.
4. Rerun changed cases and the baseline once, independently challenge the fixes, and keep failed originals. Redacted per-property reasons are useful but secondary. No broad framework redesign follows from these data.
5. Only after review, consider a separate **offline** guardian study: disposable worker with invented inputs, no credentials or network, controller death, descendant cleanup, delayed residue and supervisor restart. Keep account feasibility on a separate track; do not silently substitute simulated evidence for missing real observations.

## Reproduction and limits

Codeboy Linux x86_64, Blood 0.0.25, Python standard library, under the native heavy lock; one compiler worker, up to two competing children. No Fleet archive: local disposable copies of 15 files, [hash list](baseline.sha256) SHA-256 7a104daae4a1043a63bb15dae1eb79b0b198b0426ba7bdb7a4555cd113d79a05. Baseline binary SHA-256 68fc239a4dbde2b2e75632b414f2cf263b9797d6cbe367c63a8c678547796335. No original participant data or production binary needed.

Use bash reproduce.sh here on a trusted Codeboy checkout. It stages base/ in fresh temporary directories, runs guarded probes and leaves the disposable lab for inspection. Do not use Python optimization; assertions are part of the checks. Read observations as well as exit status: I labels discrepancies REVIEW and the integration mutant expects a checker failure. J injects source-line gates and forcibly terminates only its own test children. Its times, executable hashes and scheduling can vary. Individual commands were exercised; the convenience wrapper was syntax checked, not run end to end.

[Integrator cross-check](integration/cross.py), original binary and separate fixture builder: a single added space and a CRLF ending each returned qualified/current/none; cancellation between initialize and its reply still produced thread/start but no commit. All three replays refused with no output. J's matrix has 32 data rows (22 kills and ten controls/timing probes); the archived report corrects the original prose count of 31. K's relative links point to the unchanged sibling baseline.
