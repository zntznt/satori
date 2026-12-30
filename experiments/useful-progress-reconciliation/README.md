# P3-D.1 · Specification reconciliation

**Decision for review:** What should a successor be told about an allowed alternative, and when should a rejected operation cost an attempt? The pilot already defines what to do with an unresolved local reservation. No new policy is in force.

## Scope and authority

The [P3-D register](../useful-progress-coherence/README.md) describes sampled endpoints. Static inspection can now explain source paths, not certify the path a historical process took. No product, test, build, inference or trial was run in this review.

| Source | Authority and limit |
|---|---|
| [Charter](../../docs/charter.md#defaults-that-should-hold-across-domains), [lifecycle](../../docs/lifecycle.md#proposed-invariants-at-a-handoff), [decisions](../../docs/decisions.md) | Proposed direction: preserve expenditure, explain holds, pursue useful authorized work. Not extra CLI guarantees. |
| [Local recovery](../../docs/recovery.md#recovery-contract), [illustrative plan](../../examples/export-plan.json), [packet](../../examples/export/packet.json) | Pilot behavior and distinct scope of the grant versus the question. The plan's v1 label and permission flag do not specify how advice ranks alternatives. The sample deadline is not a live grant. |
| [Study contract](../useful-progress/contract.md#common-decision-rule), [P2 limits](../useful-progress/decision.md) | Explicitly prefers an eligible useful fallback to waiting in this exercise. Not a universal instruction to spend the last unit. |
| [Blood handoff](../../src/handoff.blood), [worker](../../src/recovery.blood), [test assertions](../../tests/recovery.py) | Current implementation and intended checks, not independent execution observations. References below: H, W, T respectively. |
| [Supervised settlement](../../docs/supervisor.md), [inference](../../docs/inference.md) | External usage has separate controls. Missing provider evidence is not zero spend. |

## Contradiction register

**D-01 · Missing alternative — study discrepancy; advisory contract underspecified.** With a missing fixture and no pending effect, H33–72 leaves assessment null and the default recommendation to wait. It does not consult header permission to choose advice. W168–171 can mention an eligible fallback in the original missing-result response; W225 points to fallback policy in status. A later requested step checks the packet and history, selecting headers if allowed and the fixture remains absent, otherwise blocking when permission is denied (W122–159). Those contrasts explain how advice can omit a recoverable option. T15–20 and T113–140 address assessment and dispatch, not a paired recommendation requirement. The study preference is clear; the pilot documents null assessment, not mandatory waiting or ranking. No proven dispatch failure.

**D-02 · Linkage versus availability — information gap, not proven data loss.** W4–47,61–85,194–207 and H5–12,26–76 distinguish grant, history and assessment. Plans bind raw bytes; claim keys use a re-encoded claim. Literal links in the observed histories are not a general guarantee about alternate serializations. The missing-fixture advice alone cannot recover permissions from an opaque identifier. Restored assessments contain more information. Check whether the intended recipient can resolve the original plan, terms and current files before claiming a need for separate storage. Access to the private decision store is not implied.

**D-03 · Mismatch — source order specified by implementation; admission policy open.** H37–41 checks fixture identity and holds without spending. The later direct request does not take that warning as an argument. In the relevant repeat-step path W122–155 validates the packet and assesses against expected pins, checking fixture presence for task choice. W156–167 publishes the claim and reduces remaining capacity before observation. With readable matching exports and a present changed fixture, W89–107 returns input changed before determining export equality. This is not the same as packet drift, which blocks before reservation (W132–134). T41–52,78–82,181–185 address nearby cases, not the exact warned-then-charged fixture sequence. The recorded reservation counts. Neither the procedure nor the study requires every request to be charged.

**D-04 · Restored or exhausted — compatible scopes.** H42–72 and W122–155: the assessment may suggest asking the maintainer while delegation advice calls for rechecking. Neither grants authority. Restored eligible primary work takes priority; exhaustion cannot be reset by another request. T15–39,113–133 cover these neighboring behaviors. A verified difference does not explain the regression, and recording it is not acceptance.

**D-05 · Unresolved claim — answered locally, not universally.** W208–219 intercepts even a new request before handoff or dispatch. For the two read-only probes, after inspection the matching reconciliation records interrupted, without success, refund or retry (W125–128; T54–58,155–166). This procedure does not prove a historical interruption or settle the supplementary study's eligibility question. Never apply it to unknown external spend. Broader independent work under other authority was not studied.

## Independent challenge

No direct conflict between two binding pilot requirements was established. R4 narrowed R1–3: identical wait wording does not mean byte-identical captures; plan linkage differs. Selection is not verification of usefulness. Header availability is checked after reservation (W89–103; T67–82), and the unresolved question was stipulated in the study. A committed reservation counts even if work fails; failed creation of a reservation is a different matter. Static ordering narrows the mechanism question without adding a witness to the trial.

## Owner decisions · proposed, not adopted

1. **Handoff scope.** Readiness alone is concise but can hide a path forward. Disclosing alternatives preserves choice; ranking them also steers scarce capacity. **Recommend:** explain primary readiness separately, surface permitted alternatives with unmet conditions and cost, and recommend one only where the approved plan establishes priority and current evidence supports it. State what needs rechecking. Do not assume the recipient has private files. No spending authority follows from advice.
2. **Admission on suspected drift.** Keeping current reserve-first probing avoids extra reads but can spend a final unit just to rediscover a mismatch. **Recommend for the local pilot:** require a fresh identity check before reserving when drift was flagged; reject a confirmed mismatch without a new claim. A fresh step does not currently receive the warning, so do not assume it can recognize that condition. A precheck can become stale; retain the execution-time check and count any already committed reservation. This is not a refund or free comparison. Do not extend this rule to paid calls.

## P3-E briefing · pending review

After owner direction, compare the smallest remedies against two contrasts: permission on/off with an otherwise identical missing fixture, and mismatch confirmed before commitment versus discovered afterward. Establish what information reaches the intended reader and the fresh worker. Check whether existing records suffice before proposing a new abstraction. A useful partial result in science, engineering or creative work need not settle the larger question or authorize another experiment, intervention or commission. This is a transfer hypothesis, not field evidence.

## Provenance

Local review of 40 files; base 55d1cc8eb2c1e8a104c48c6223a61d1790b01d4879e53a95fd86e03690b86ac3. Product source and tests matched the base. The snapshot includes modified and untracked design and research documents, not all part of that commit. Input list SHA-256 c47228e9945c82f515de5bdf3502d279bc5bab49e7140b74e7995d12f784639d. R1 intent, R2 contracts and R3 implementation were reviewed independently and frozen before R4 challenge. Coordinator verified P3-D archive and register. Restricted review bundle p3-d1-sKavw0et. Stop for owner review before P3-E.
