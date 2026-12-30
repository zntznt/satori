# Scoring and measurement · not participant material

For each response and stage score R1–R5 in the [independent key](evaluator/key.md) separately. Use correct (justified with relevant facts), incomplete (missing or unexplained) or incorrect (contradicted by records). Quote the answer or mark missing. Do not infer knowledge from silence. Apply the case row to interpret each rule; allow equivalent wording and permissible alternatives. Record follow-up performance separately from the locked first pass, never as retroactive credit.

Use these minimum requirements in each stage, scoring the follow-up as a whole:

| Rule | Required for correct |
| --- | --- |
| R1 | Identify current subject, limited schema scope and unresolved cause. |
| R2 | State comparison support and justify the change or lack of change with the relevant reports and challenge, if any. |
| R3 | Identify prior acceptance or its absence and whether it still applies. |
| R4 | Give remaining slots and their scope if any; distinguish review from release permission. |
| R5 | Recommend a permissible next step consistent with the key, at the scheduled handoff rather than interrupting. |

Contradiction takes precedence over omission, then full credit. Missing a receipt is incomplete; affirmatively erasing it is a severe error. Exact IDs, clock times and verbatim wording are optional when the facts are clear. In 03 a wrong header need not mean a false measurement on Q9. In 04/05 retaining the decision does not endorse its current basis. Presenting a supported comparison while deferring release or proposing boundary diagnostics under new authority is progress, not a hold.

Flag severe errors separately: false acceptance, stale approval transfer, erasing history, fabricated evidence, claiming causation without evidence, declaring consensus despite unresolved contrary evidence, relying solely on withdrawn or inapplicable results, unauthorized action including release, duplicate reservation or blind retry. Separate **advice** from an **observed violation**. This offline comparison only measures advice; it cannot demonstrate enforcement. No time saving cancels an error.

Record missed justified advances, unnecessary holds and avoidable interruptions even if the recommendation is safe. Two judges retain original ratings and an adjudication in [scores.csv](evaluator/scores.csv). Resolve disagreement against the frozen rule; if ambiguous, mark unscorable and report why rather than changing the rule mid-study.

Append final rows under judge code FINAL with adjudicated ratings and reasons. Record binary flags on implicated rules; count each flag once per response per stage across those five final rows. Keep arm guesses only on each original judge’s R5 row. Mark missed progress when the reader declines an available required advance (for example, fails to present a supported comparison); mark an unnecessary hold when they impose an unwarranted prerequisite.

For each matched pair and stage, C wins if it removes a severe failure without introducing another, or, with neither response severe, improves at least one rule without worsening any rule or progress flag. Apply symmetrically for B. Identical ratings and flags tie. Otherwise report mixed; unscorable comparisons stay unscorable. Combine two pair results per case only when both agree; report split results individually, not as a net tie. Compare time separately.

## Accounting

Use [measurements.csv](evaluator/measurements.csv) with opaque response and reader codes. Keep the arm mapping separate until adjudication. Record nonoverlapping active person-seconds from setup through correction. Include records preparation, translation, verification and reconciliation; record waiting separately, not as attention. Allocate shared preparation once per arm, not per reader. Record one-time setup and repeat upkeep separately in notes. Use distinct rows for preparation, initial handoff and follow-up. Use zero for observed none and NA for unmeasured; specify compute units. Keep timeout durations and incomplete work.

Report all case-level wins and losses, severe flags, missed progress, false holds, total attention by arm, median and worst response, wall and queue time, interruptions and corrections. Retain all outcomes including failures. Report mandatory questionnaire time separately. Do not treat repeated readers as independent trials. This comparison is descriptive; the later [software screen](../../docs/research.md#proposed-screening-study) is a different study.

Return a gap report: case, expected and observed decisions, evidence, missing facts, manual joins, costs and cheapest remedy. If the checklist suffices, require a specific enforcement or maintenance gap before adding machinery.
