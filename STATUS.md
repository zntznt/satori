# Satori — current handoff

**Objective:** Leave one bounded engineering decision with Satori and return
to useful progress, evidence and the smallest decision still needing a person.

**Release:** [Unattended objective completion](docs/backlog-workspace-plan.md)
is proposed, not implemented or authorized by this handoff. It supersedes
the workspace-first proposal. See [development rules](AGENTS.md) and
[product charter](docs/charter.md).

## Delivered baseline

At 229e0db the Blood workspace can edit a backlog, launch it with W/W+,
and refresh eligibility. Bounded batches, independent fallback after a
known text mismatch, background results and kept-input assignments exist.
The direct-launch change passed 43 offline checks; that is not a field
trial of the proposed release. See [operator guide](docs/live-codex.md).

## Gaps and deviations

- Schedule order controls eligibility; it does not transmit draft contents.
  Sending kept text to another worker requires a disclosed input and grant.
- Batch history and current eligibility do not yet answer one versioned
  objective with evidence across outputs and a durable explanation of stops.
- No demonstrated reduction in owner effort versus a durable checklist.
  Watch mode and additional filters are deferred, not release criteria.

## Next executable action

When implementation is authorized, start [the baseline](docs/backlog-workspace-plan.md#1-establish-the-baseline-before-building-more-ui).
Compare the guide's stop instructions with the reservation lock and stop
handling in src/batch_controller.blood. Identify a real discrepancy before
commissioning work; reuse retained evidence where possible. Then carry the
release through the remaining internal checkpoints without repeated approvals.
No grant or remaining attempt count can be inferred from this file.
