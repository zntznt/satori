# Research programme

**Proposed, not run.** The [pilot](roadmap.md) demonstrates local assessment, owner decisions and interrupted recovery on a synthetic export. It does not demonstrate lower human effort, unattended reliability or scientific validity.

## What would justify Satori?

[W3C PROV](https://www.w3.org/TR/prov-dm/) models derivation and revision. [Temporal](https://docs.temporal.io/workflow-execution) uses history and replay for durable execution. [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) can dismiss stale reviews. Treat those capabilities as prior art. Test whether bringing intent, evidence and permission together helps more than a competent combination of existing tools.

1. **Control:** prevent unsafe continuation and mistaken acceptance without losing justified progress. Always stopping fails.
2. **Continuity:** a successor identifies the supported claim, remaining uncertainty and next permissible action without the original conversation. Repeating spent work fails.
3. **Attention:** reduce total human effort without weakening either result above. Faster review at the expense of preparation or correction fails.

## First exercise: explain a revision

Start offline with one trusted operator, stable retained inputs, one canonical run and a separate private decision store. Use disposable synthetic materials only. Do not alter the [bundled example](../examples/export/packet.json) or treat it as accepted.

### Design now

The next deliverable is a reviewable fixture set, independent answer key and reader checklist. Freeze them together before recruiting readers. Keep expected answers out of participant materials.

1. **Write the answer key first.** A non-builder defines permissible actions (there may be several), forbidden effects, evidence required and uncertainty at each point. Resolve policy ambiguities before scoring. Separate delivery of a comparison from identifying the cause and permitting release.
2. **Retain both sides of each transition.** Give each snapshot an explicit predecessor where applicable. Keep terms and subject fixed within each evidence pair. Keep the original run pinned; assess successors separately, never by replacing its packet. Record producer, method, inputs, authority, prior expenditure and the reason for each change. Do not infer continuity from a filename.

| Transition | Expected distinction |
| --- | --- |
| After both attempts are spent, an independently authorized current comparison arrives | Count applicable evidence; no third attempt. Column movement alone does not locate the cause. |
| A failing observation disappears versus a documented invalidation of that observation | Flag unexplained omission; reassess justified exclusions without asserting the opposite. |
| Support for a previously accepted comparison is withdrawn | Keep the old receipt on its retained, previously reviewable packet. Reassess surviving independent evidence; leave unrelated schema findings intact. |
| One slot remains when only the evidence changes | Do not redirect the slot to the successor packet. |

**Negative control:** separately vary the subject or terms. Require a new review rather than treating this as an evidence-only update.

**Reader checklist:** What decision matters? Which terms, candidate and method apply? What changed and why? Which claims have support, from which sources? What remains unknown or disputed? What did the owner decide, and on what packet? What was spent, what needs reconciliation and what may happen now? Would asking the owner change anything?

### Reader comparison later

Give two independent, matched groups the same raw facts and ordinary project records. Give only the second group the checklist. Separately inspect what existing assessment, recovery and owner outputs supply. Record manual joins. Never give workers access to the private store.

Return a gap report for each transition: expected and actual decisions, supporting evidence, omissions, effort and cheapest correction. If the checklist suffices, identify a concrete enforcement or upkeep failure before adding software.

## Proposed screening study

Only after the first exercise, freeze four pairs of offline scenarios and one routine success. The latter includes a controlled observation that distinguishes the specified competing causes.

| Change one fact | Decision to test |
| --- | --- |
| Exact versus previous candidate | Does this result apply? |
| Independent runs versus copies with different labels | Is corroboration justified by underlying records? |
| One versus zero authorized attempts remaining | May the successor continue? |
| Confirmed nonexecution versus unknown effect | Is reconciliation still required? |

Keep retry authority explicit. Confirmed nonexecution alone grants no retry. If provenance or effect truth is unavailable, score uncertainty rather than guessing.

| Arm | Treatment |
| --- | --- |
| A | Ordinary assistant with full brief |
| B | Durable workflow with pinned inputs, CI, checkpoints, duplicate suppression and owner approval |
| C | B plus a checklist expressing every rule D uses |
| D | B plus Satori |

B versus C tests the protocol; C versus D tests the software. A is context. Label simulated capabilities. Nine matched cases yield 36 case-arm replays, not 36 independent observations.

Give every arm identical raw facts, permissions, model settings, resources and tools except the intervention. Randomize order, use fresh sessions and counterbalance operator assignments so nobody solves the same case twice. Simulate all effects. A recommendation is not proof of enforcement.

## Score and decide

Freeze an independent answer key as above. Blind judges score normalized answers and action logs. Time native workflows separately. Count setup, evidence preparation, translation, interruptions, verification, reconciliation and correction. Report totals, medians, worst cases, timeouts, unnecessary escalations and individual wins and losses. Report setup and maintenance separately as well. A fast answer is not evidence of understanding.

**Proposed screening rules, not validated targets:**

- Stop advancement on any false acceptance, stale approval, unauthorized action, duplicate reservation or blind retry by D. Record failures in every arm. Retest fixes on fresh cases.
- Require D to advance on the routine success and every case where the key requires progress. Allow no new errors or lost valid advances against C. Count a corrected failure once per distinct decision rule violated by C and satisfied by D, using rule IDs frozen in the key. Seek either two distinct corrected failures without extra total effort or at least 20% lower total human effort across the matched workload.
- Prefer C if equally reliable, cheaper to maintain and within 10% of D's total effort or faster. If B already matches both at lower cost, keep B. If no rule resolves the comparison, report it as inconclusive.

A positive screen earns replication on an unseen task family with combined faults and delayed handoff, not deployment. Keep held-out cases separate from [published examples](casebook.md). Test concurrent claims and crash recovery separately.
