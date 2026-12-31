# Product charter

**What can someone now reliably accomplish with the same time, attention and resources?**

This charter governs product direction. Challenge its assumptions explicitly;
do not redefine an outcome to match an implementation. See the
[roadmap](roadmap.md) for sequencing and [current handoff](../STATUS.md)
for delivery status. Product goals do not grant execution authority.

Satori starts with software architecture and engineering. Scientific investigation and creative production are tests of whether the design generalizes, not promised integrations.

## Objectives

1. **Preserve intent.** A replacement worker inherits the terms, deadline and remaining allowance, even if it changes the plan.
2. **Bound autonomy.** A worker can diagnose a problem, prepare a remedy and stop before applying it. Discovering a useful task never grants permission to perform it.
3. **Coordinate capabilities.** Check that tools, information, resources and permissions are available together. Two machines with complementary features don't necessarily make one usable execution environment.
4. **Make outcomes defensible.** Show which version met which criteria, what evidence was excluded and what remains uncertain.
5. **Support discovery.** Let research challenge a plan without rewriting it. Record an unexpected result separately from the verdict on the original objective.
6. **Transfer knowledge.** Ask whether a successor can use a handoff on a new case, not just repeat the last answer.
7. **Protect human attention.** Bring back consequential choices, not a transcript to supervise. Preserve resources for interactive use.

Assess delivery, understanding and new capability separately. A failed reproduction might teach a useful technique. A single successful run might be luck.

## Defaults that should hold across domains

Human direction, safety and data integrity come before throughput. Keep decisions inspectable and data movement minimal. Use conventional code for rules; spend inference on interpretation, creation or judgment. Keep the core useful without a model or permanent desktop. No mandatory cloud service, hidden paid fallback or automatic overages.

The default mode follows the approved plan. Diagnose within its allowance, switch only to an explicitly eligible alternative, and stop when there is no authorized move. People should be able to define different modes, work types, workflows and evaluation methods. No extension can enlarge its own authority.

## How to earn a new abstraction

Find two situations the current description treats as identical. Show why they require different decisions. Preserve the smallest missing distinction and turn the counterexample into a test.

For example, a failed reproduction and a newly discovered visual effect can describe the same picture. Preserve both judgments. Don't change the brief just to call the attempt a success.

## Why start with a handoff?

A handoff tests whether the work survives the loss of the conversation. Give a successor the result and change one fact. Can they tell what still holds, what they may do and whether the change matters to the original decision?

Two exporters can produce [identical files for different reasons](../experiments/open-investigation/README.md). One reverses the columns. The other preserves an order already reversed upstream. Comparing the files against a baseline can establish a difference without locating its cause. Accepting that comparison as useful work leaves the causal question open.

Three defaults follow:

- **Name the decision.** If neither explanation affects a release and the brief allows stopping, retain the uncertainty without interrupting the owner. If the distinction determines release eligibility, surface it.
- **Protect promised work.** Give exploration its own allowance and stopping rule. An interesting lead should not consume the last attempt reserved for the original question.
- **Keep judgment with the right person.** A policy can select a permitted next action. Domain practitioners decide whether the experiment was sound, the tradeoff acceptable or the collection successful.

## What would make Satori unnecessary?

Start with a versioned brief, existing runner, retained evidence and ordinary human review. Compare that workflow with and without a short checklist. Count the effort of preparing, verifying, correcting and resuming work. If a checklist supports equally good decisions at lower total cost, keep it. A scheduler, dashboard, general workflow language and new machine management system are outside this pilot.

The pilot allows a local, navigable handoff for jobs the owner selects,
including explicitly authorized, bounded batches. A batch may run detached;
it is not an open-ended scheduler or permission to select arbitrary new work.
It should show what needs attention and let the owner respond without reconstructing
a conversation. Deferring a situation does not clear a blocker. Recording a
preference does not verify a claim, change the assignment or authorize work.
This exception does not extend to general monitoring or a network service.

[Design decisions and open questions](decisions.md) · [How to test the proposal](research.md)
