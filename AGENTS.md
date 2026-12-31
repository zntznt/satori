# Developing Satori

**Do not substitute managing work for doing it.** Deliver a capability an
owner can use. Tests, plans, dashboards and demonstrations can support
that capability; none alone proves the promised outcome.

## Start here

Read [STATUS.md](STATUS.md), the [charter](docs/charter.md) and the plan
linked from STATUS. Check the working tree and relevant code before
relying on the handoff. Use shared memory for context, not authorization.

- **Charter:** why Satori exists and which tradeoffs govern the product.
- **Roadmap:** direction and sequencing. Historical milestones are not a queue.
- **Release plan:** scope, exclusions and acceptance criteria for one outcome.
  A proposal is not approval. An approved plan does not override the charter.
- **STATUS:** current facts, deviations and next action. Correct stale claims
  from evidence; never use status to quietly change scope or success criteria.

If documents disagree, preserve the stricter permission boundary. Resolve
factual drift against the implementation; raise material product conflicts
rather than silently picking the easier target.

## Work in complete capabilities

- Name the owner decision or action this work improves. If the connection is
  unclear, redirect effort to the missing capability before adding machinery.
- Within an authorized release, proceed through implementation, verification
  and delivery. Solve ordinary obstacles and choose better implementations
  independently. Do not ask for a new "go" at each internal checkpoint.
- Challenge counterproductive policy with a concrete counterexample and an
  alternative. Ask for judgment on material changes to intent, architecture,
  risk or authority, or access that genuinely blocks progress. Continue
  independent safe work. Never infer permission to spend, disclose or execute.
- Build the product in Blood. Keep policy choices configurable and separate
  from enforcement. Justify fixed constraints; do not turn a pilot example,
  model, or workflow into a product invariant. Reuse existing mechanisms.
- Prefer useful real work within current grants. Use deterministic checks for
  failure cases. Distinguish implemented, offline-verified and field-observed
  behavior. If a trial is blocked, report the gap; do not lower the bar.
- Keep STATUS short. Update it when the next action, authority, delivered
  capability or material blocker changes, not for routine tool calls. Record
  durable decisions in shared project memory without copying private inputs.

## Independent alignment review

At a meaningful release boundary or a material pivot, get a fresh reviewer
who did not author the change. Start them from the charter, original release
criteria and actual artifacts, not just the author's narrative. Ask:

1. What can the owner now accomplish that they could not before?
2. What work advanced unattended, and what still costs human attention?
3. Did we solve the problem, or mainly improve its surrounding machinery?
4. What could be removed? What evidence challenges the plan itself?

Resolve material findings or report them explicitly. If independent review
is unavailable, say so. Do not label self-review independent. No per-commit
review ritual, new approval system or mandatory report template.
