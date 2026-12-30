# P3-E · What should change next?

**Proposal for owner review, not adopted policy.** Start with a human-readable handoff improvement. Decide separately whether a resumed operation should spend its last slot checking that a missing fixture really came back. No implementation, specification revision or roadmap change is part of this review.

## Decision package

| Decision | Recommendation | Tradeoff |
|---|---|---|
| A · What does the successor receive? | **Disclose the conditional alternative**, its scope, cost, and what must be rechecked. Keep the current JSON shape. | Better than a bare wait instruction for a reader without the plan. Wording changes can affect exact-string consumers. It is not a ranked recommendation or machine contract. |
| B · When is a slot spent? | **Separate, optional restoration-only check** after a recorded miss. Hold on a confirmed wrong return before reserving. Otherwise keep the existing accounting boundary. | Protects the last slot in the observed contrast, not all drift. Repeated reads under lock, error precedence and resubmission semantics need explicit approval. |
| Shared planner | **Do not introduce one.** Reuse current facts and pair tests of what advice says with what a fresh step can do. | Two paths can drift, but their inputs and obligations differ. A common decision object would not supply a missing owner preference. |

## Why these are narrower than A3 and B3

The [reconciliation](../useful-progress-reconciliation/README.md) establishes that a permitted fallback can disappear from advice without disappearing from task selection. The study explicitly preferred a useful header check. A generic pilot grant permits it but does not say whether the question still matters or whether saving the final attempt matters more. **Disclosure is a first increment, not a claim to have satisfied ranked A3.** If ranking is required from day one, resolve that policy and evidence boundary before coding.

E2 proposed checking only a returning fixture; E3 challenged the asymmetry and proposed checking every present fixture. E4 favored the smaller contrast with explicit conditions. The recommendation here keeps initial discovery chargeable. If even a first-step mismatch should be free, reject the narrow boundary and review the broader option explicitly. It is reasonable to retain reserve-first if the probe itself is what the attempt buys.

## Owner review

1. **A:** Is the intended recipient an authorized human deciding whether to request another generic step? If yes, approve conditional disclosure alone. If the reader is automation or requires ranked advice, do not rely on prose.
2. **B:** Should returning-fixture identity be a non-spending admission check? If yes, also accept that a bad return can mask a simultaneous export read error, an unclaimed ID may spend later on a different task, and rejected checks can repeat without an attempt charge. Otherwise defer B. A does not depend on it.

## Supporting artifacts

- [Conceptual model](model.md) — separate purpose, permission, priority, action and evidence.
- [Invariant and policy map](boundaries.md) — limits on transfer across five domains.
- [Blood pilot proposal](pilot.md) — scope, sample advice, failure paths and non-goals.
- [Verification matrix](verification.md) — proposed contrasts and expected observations, not test results.
- [Deferred research register](deferred.md) — what would justify additional machinery.

## Review trail

Base 55d1cc8eb2c1e8a104c48c6223a61d1790b01d4879e53a95fd86e03690b86ac3 plus draft material frozen for P3-D.1. Verified that archive and its 40 source inputs against the checkout. The P3-E input manifest covers 45 files including review criteria and prior corrections. Three independent sessions reviewed advisory semantics, charging and transfer; their reports were frozen before a fourth challenge. Baseline list SHA-256 166dd4e23482956a50ff1abd26e52229ffd88883900d953cd65997cba3c9788a; first-wave list 2b33ef87b81423c7e277fafba8118a41cc8fe58a90ed02eeeff77a15e341dc45. Restricted bundle p3-e-On9cPxIg. Static review, no replay or new inference experiment. Stop here for owner review.
