# Design decision register

M0 is a documentation and research proposal, not a release. Read [the charter](charter.md) for purpose, [the model](lifecycle.md) for terms and [the roadmap](roadmap.md) for implementation status.

## In use in the pilot

| Choice | Reason and limit |
| --- | --- |
| Local Blood CLI with deterministic checks | Keep decisions inspectable without an inference service. The [language comparison](../experiments/acceptance/bloodwork-02.md) concerns a bounded exercise, not universal performance. |
| Exact review identity and a separate owner store | Reject changed submissions while preserving the reviewed decision. [Local store access](decide.md) is a trust assumption, not identity verification. |
| Reserve before attempting work | A restart must not silently refund an attempt. [Local recovery](recovery.md) does not arbitrate independent copies or hosts. |
| Separate proposed model output from checked observations | A [local model](../experiments/local-trial/README.md) reversed the move. Use deterministic comparison where it suffices. |

## Proposed defaults, subject to counterexamples

- Start with one versioned brief, runner history, retained evidence and a bound decision. Split storage only when their lifetimes or access controls require it.
- Follow the approved plan. Diagnose within the grant, switch only to eligible alternatives, and reserve separate permission for exploration. A custom mode cannot grant itself rights.
- When priorities conflict, protect people, data, authority and resource limits first. Preserve honest uncertainty even at the cost of completion. Prefer promised work to opportunities and useful progress to utilization.
- Defer permanent supervision, automatic amendments, dependency graphs and multi-host scheduling. Reconsider when a specific failure survives a simpler remedy.

## Open decisions

| Question | Safe interim boundary | Evidence needed to revisit |
| --- | --- | --- |
| Who can amend terms or renew authority? | Stop at the original limit; require an explicit new grant. | A worked example identifying the authorized issuer and old obligations. |
| What happens to reserved work on revocation? | Block new dispatch; reconcile possible effects without assuming cancellation. | Interruption cases before and after dispatch. |
| Can a decision supersede another on the same packet? | Preserve the original receipt; do not overwrite it. | A correction case with an unambiguous decision history. |
| What evidence should survive, and for how long? | Use disposable synthetic snapshots only for the study. | Reproduction needs weighed against privacy, deletion and access obligations. |
| Does a discovery or conclusion need independent storage? | Record its scope and provenance alongside the investigation. | Two cases requiring different decisions that the simpler record cannot distinguish. |

These boundaries guide planning. They are not additional guarantees of the CLI. The [research programme](research.md) defines how to challenge them.
