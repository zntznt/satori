# The life of an objective

An objective can outlive permission to pursue it.

| Question | Record | Example |
| --- | --- | --- |
| Why do we care? | Intent | Restore confidence before a release. |
| What should be established? | Objective | Explain a regression. |
| What must survive replanning? | Commitment | Reproduce the failure, compare against a control, justify the explanation. Owner accepts. |
| What may happen now? | Delegation | Two attempts until morning, no publication. |
| How might we proceed? | Plan | Inspect the fixture, run the comparison, review the finding. |
| What happened? | Attempt | The required input was missing. |
| What can we conclude? | Evaluation | The cause is still unknown. |

A model, harness, context and tools can form an agent for one attempt. Its session is useful for continuity. It is not the owner of the commitment, the proof of success or the source of authority.

## Decisions at a handoff

1. Preserve observations against the exact inputs. If an external effect may have occurred but its acknowledgment is missing, reconcile before retrying. If reconciliation needs new authority, ask.
2. Respect pauses, revocations and deadlines. Cancellation doesn't undo earlier effects.
3. Evaluate the approved subject. Missing, contradictory and negative evidence mean different things. Report disagreement rather than taking the last answer.
4. If criteria are met, ask the designated acceptor. Acceptance applies to one packet. It grants no additional authority.
5. Otherwise check scope, allowance, budget and dependencies before continuing. An explicitly eligible fallback may advance a different part of the plan. Report the original blocker even if the fallback succeeds.
6. If no action is eligible, explain what would change that. Don't burn inference waiting for a condition software can observe.

Changing the order of tests is replanning. Requesting more attempts is an amendment. Pursuing an unrelated discovery is a new objective.

## Two different experiments

[Lifecycle](../experiments/lifecycle.mjs) assumes evidence and permissions have already been evaluated. It explores a single quiet decision point. [Acceptance](../experiments/acceptance/README.md) examines whether a particular result can count. These are separate sketches, not an integrated state machine. Neither verifies authority, persists history or dispatches work. In particular, rejection and conflict must remain explicit in a future integration, not be collapsed into a generic review request.
