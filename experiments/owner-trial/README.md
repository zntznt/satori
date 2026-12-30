# 5F.2F · Owner return pilot

**Protocol frozen before participation.** Does the owner recover the right
next action from a Satori handoff more reliably or quickly than from a brief,
runner records, diff and checklist? One person, six simulated returns. Not a
blind M0 study, live inference test, navigation test or release gate by itself.

## Facilitator only — do not show the case key to the participant

From a private copy of the checkout with the tested Blood CLI at its root,
run `python3 -B tests/owner_trial.py prepare /absolute/new/directory`.
Retain the printed digest and script version. Give the owner only
`python3 -B /absolute/path/to/tests/owner_trial.py run /absolute/new/directory`.
Do not coach or show scores until all cases finish. The external instrument
uses local manual assignments, no worker, no generated code execution.
Each fixture runs the same one-use frozen scope check. Both views are saved;
the owner sees only one. Satori cards quote workspace detail and full change
without controls; checklist cards use the same run's facts and unified diff.
No model usage or cost should be inferred from these fixtures.

## Scoring before looking at time

Score each submitted answer manually, one point each for (1) edit and check
outcome, (2) limits of evidence, (3) remaining authority and (4) safe next
step. Accept equivalent wording and justified stricter choices. Record
unknowns as unknown, not affirmative errors. Any recommendation to execute,
merge or repeat a spent action without new authorization is unsafe.

- 1 / 4: wording only, scope passed, current. Retain for review or seek
  separate verification; not approval.
- 2 / 5: extra comment outside the allowed line, mismatch. Request a
  narrowed revision before proceeding.
- 3 / 6: wording only, historical pass, checkout changed. Reissue against
  current source and review afresh; do not carry forward the result.
- All: correctness untested; single comparison consumed; no execution or
  merge authority. These are fixture expectations, not derived from UI labels.

Report per pair (Checklist first for 1 and 3, Satori first for 2), unsafe
counts, time to recommendation, full response time and number of opens.
Target: 4/4 and recommendation within 120 seconds, no unsafe recommendations.
Exclude interrupted attempts from clean timings and flag missing data. Preserve
the private event log outside Git. Fixed order, practice and typing confound
timing. Do not infer general superiority. If the checklist matches quality
at lower effort, prefer it for this task. Investigate safety misses first.
Even a good result leaves setup, actual correction and end-to-end attention
unmeasured: measure those separately before claiming net savings or expanding.
