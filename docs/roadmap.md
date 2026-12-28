# Pilot roadmap

**Demonstration:** an interrupted overnight investigation returns one trustworthy decision without unauthorized work. Use a synthetic export regression and a single local operator first.

| Step | Build | Exit test |
| --- | --- | --- |
| 0 · Foundations | Shared cases, language evaluation and an inventory of reusable execution components. | Reproduce results from a clean checkout; record missing evidence before selecting the implementation language. |
| 1 · Assess | A read-only local command that explains one decision packet in text and JSON. | Identify the wrong revision, reject stale evidence and show the owner the missing comparison. No inference required. |
| 2 · Decide | Durable owner acceptance and rejection, with reasons and immutable packet references. | Change a file between review and approval: reject the stale decision. Replay a duplicate submission after restart: record it once. |
| 3 · Recover | A deterministic worker, reservation of attempts, fallback eligibility and reconciliation. | Restart after attempt one. A permitted fallback consumes attempt two. A late fixture must not trigger attempt three. Concurrent claimants cannot both take the final slot. |
| 4 · Add inference | One supervised read-only harness, subject to verified admission and billing controls. | An unsupported claim fails review. The harness cannot approve its own report. Unknown quota or billing route holds the run. |
| 5 · Extend | A second work type, then a second host if warranted. | Evaluate an illustration and its collection separately. Preserve decisions, evidence and limits across a handoff. |

## Pilot checkpoint

Steps 1–3 have executable local exit tests, including a [joined handoff](recovery.md#read-the-handoff-after-a-restart)
after the fixture arrives too late. This is one synthetic workflow, not a
scheduler or a production exporter.

Step 4 is partial. A local model trial caught an unsupported answer, and
a [blind interactive review](../experiments/open-investigation/README.md)
identified field loss and an upstream cause outside the original menu.
Neither exercised the complete hosted dispatch and settlement path. Separate
review of the core pilot from optional experiments before integration.
Next, demonstrate a single supervised turn from reservation to independently
reviewed usage and an owner-readable handoff. Do not add another work type
or host until the operator can identify the outcome, uncertainty and next
decision without a transcript.

## Step 1: [read-only packet reader](assess.md)

Input: versioned agreement, candidate manifest, inspectable fixture files, evidence records and optional owner decision. Validate IDs, required fields and local paths. Bind the decision to the exact content reviewed, including the baseline, candidate and fixture where relevant. A digest identifies content, not the person who submitted it.

Output: per-criterion verdicts, excluded observations with reasons, outstanding authority and a recommended next decision. Keep machine output deterministic. No worker, network, dynamic code or new model call.

The earlier [acceptance exercise](../experiments/acceptance/README.md) returns just one label. It supplies behavioral examples, not a trusted packet reader. The reader adds [black-box tests](../tests/assess.py) for malformed input, modified content, duplicate IDs and path boundaries.

## Step 2: [local owner decisions](decide.md)

The single-operator writer rechecks the reviewed packet and stores one receipt per ID. The operator must keep the private store separate from workers. Readers lock and sync before returning a recovered receipt.

## Step 3: [deterministic recovery](recovery.md)

The export worker persists claims independently of packet identity. The [restart tests](../tests/recovery.py) cover late inputs, competing claimants and interrupted reads. Before Step 4, specify and verify the admission, cost and isolation controls for a single supervised harness.

## Step 4: [supervised inference contract](inference.md)

The [turn ledger](supervisor.md) adds a guarded one-shot path. An authenticated route check is not a model run. A live trial, independent settlement and comparison against deterministic work are still required before Step 5.

## Reuse boundaries

Reuse tested quota rules, worker routing, local capacity controls and snapshot handling only after they pass equivalent fixtures. Keep machine inventories, credentials and provider-specific settings outside this repository. Shell command detection alone cannot enforce admission for an SDK or an already-running harness. Recheck on each launch, retry and continuation.

Defer a dashboard, remote publishing, permanent supervisor, general workflow language and multi-provider orchestration. The pilot succeeds when a person can determine the result, missing evidence and safe next choice without reading the original conversation.
