# Before 5D.5: can we account for one subscription turn?

**Planning only.** [5D.4](coding-validation.md) proved local orchestration,
not provider accounting. Decide whether to pursue native subscription
dispatch, propose a narrower operating policy, or deliver the next useful
workflow without native dispatch. No live pilot is authorized.

## Decision to make

Could an owner return after a disconnect and determine which request ran,
what it consumed and whether it was included, without relying on the lost
session? Separate four claims. None proves the next:

1. **Spend prevention:** can an enforceable subscription-only policy rule
   out paid fallback, reloads and overages before submission?
2. **Attribution:** what identifier can Satori retain before the first
   uncertain send? Can an operator match it to a provider record even
   when the worker never received a turn ID?
3. **Outcome:** does the record show acceptance, usage, included versus
   charged status, retries and finality? When, if ever, is absence proof
   of non-delivery rather than a reporting delay?
4. **Work value:** can a human review the proposed change and evidence?
   A good proposal is not proof of accounting, or vice versa.

## One bounded investigation

1. Read the [existing evidence requirements](supervised-trial.md#before-requesting-a-turn)
   and [settlement procedure](supervisor.md#settlement). Inventory prior
   redacted project findings; do not rerun old probes.
2. Compare **Codex with ChatGPT subscription first**, then **Claude Code
   with Claude subscription** as a separate candidate, not a fallback.
   Use current first-party documentation, published schemas and available
   offline version metadata. Check plan eligibility and permitted automation
   separately. Never infer subscription features from API billing tools.
   Note whether another harness would change the underlying evidence source;
   do not expand into a general framework comparison.
3. For each route, map the observable fields and their producer, operator
   access, retention, reporting delay, granularity and independence from
   the worker. A provider record visible only to a human can qualify for a
   supervised pilot, not automatic reconciliation. A local transcript,
   token notification or account-wide delta alone cannot qualify.
4. Walk the cases below on paper using only identified evidence. Stop after
   these two routes and one evidence pass. If a fact requires account access,
   describe the smallest redacted owner check that would resolve it. Do
   not perform it or send a test prompt. No authentication, inference,
   account changes, project disclosure or runtime edits in this investigation.

| Case | Required distinction |
| --- | --- |
| Setup fails before reservation | No turn sent versus an uncertain send |
| Disconnect after send, before acknowledgement | Accepted versus not delivered, without a returned turn ID |
| Turn ID received, result lost | Usage and subscription outcome independent of the answer |
| Parallel account activity or automatic retry | This request versus unrelated activity or multiple attempts |
| Delayed, absent or contradictory records | Pending versus final; preserve conflicts and never infer zero |

## Deliverable and stopping rule

Return one dated comparison with primary links, scope/version, a verdict
per claim and case, and one recommended next build. Distinguish verified,
documented but untested, unknown and contradicted. Missing public
documentation means unknown, not impossible.

- **Evidence route identified:** name exactly how the operator would
  correlate a turn and what still needs confirming. Only then assess the
  remaining isolation, termination, eligibility and owner approval gates.
- **Spend prevention plausible but accounting incomplete:** propose a
  separate owner decision on whether a capped, single-attempt workflow
  that permanently consumes ambiguous allowances and stops for review
  would be useful. Compare lost capacity, unresolved usage and owner
  effort against the existing rule. This is not an approved exception.
- **No adequate route:** keep native dispatch blocked. Prioritize a real
  owner-selected assignment via manual exchange and a fresh-process
  handoff. Measure manual interventions, review time and whether the owner
  can identify the next decision within two minutes. Do not build another
  simulator or migrate harnesses without evidence it removes the blocker.

All branches preserve no paid overages, no automatic retries on uncertainty,
no substitution and separate authorization for verification. The current
5D.5 gate remains unchanged unless the owner explicitly revises it.
