# P3-A · Interrupted Investigation — evidence collection

**Collection, not evaluation.** Read [protocol](protocol.md), [independent preflight](preflight.md) and [collection record](record.md). No trace proves internal execution. This is not a study of human attention or autonomous performance. No models, accounts, network calls or live provider are part of the experiment.

## Reproduce the apparatus, not a submission

Use only the reviewed Linux pilot on a stable, private local filesystem with exclusive stewardship. The [P2 lab](../useful-progress/README.md) supplies instrumentation and construction routines. Use Blood 0.0.25 and Python with assertions enabled. Keep raw materials outside the checkout. Never expose construction records, schedules, siblings, reference judgments or archive paths to readers.

1. Verify `sha256sum -c code.sha256` here, and `sha256sum -c freeze.sha256` in P2. Use the native heavy guard, one compiler worker and one invocation at a time. In a new private directory create P2's two builds, repeat its dummy calibration and run `python3 -B calibrate.py ABS_NEW_CALIBRATION_ROOT` here. This uses a dummy CLI and mocked construction metadata, not trial data. It exercises a refusal followed by a request, exit status, exact streams, persistent effects, false output, malformed bytes, timeout, missing program, injected interruption, replay prevention and between-call drift. Interruption here is an exception between calls, not a test of machine failure.
2. Only with separate study authorization, construct a **new** P2 batch with fixtures.py. Never copy or reissue a previously collected batch. Under a private (0700) lab directory use names batch, freeze.json and raw. Call `python3 -B collector.py prepare ABS_BATCH ABS_FREEZE`. This rechecks P2 before serializing order, commands, settings, readiness and input digests. Retain the printed freeze hash independently. Cross-check the actual build against a trusted reference and check the claim and closure are absent. A manifest's assertions about its own inputs are insufficient.
3. **Stop for independent preflight.** This software is not a permission service. Only after explicit clearance for that precise freeze may a steward invoke the run subcommand once, with the same batch, freeze, fresh absolute raw directory and verified freeze SHA-256 in that order. No answer key is used. An exclusive sibling claim consumes the entire batch. No retries, alternative outputs, copying or resumption. Treat any failure to finish as a retained incident. Changing paths or deleting files defeats these local assumptions.
4. For a complete closure only, `python3 -B views.py ABS_LAB FREEZE_SHA256` verifies retained raw evidence and generates the four derived directories. It never invokes Satori. If integrity fails, quarantine; do not recollect. Retain fragments for an explicit missing-evidence review.
5. Run `python3 -B verify_archive.py ABS_LAB FREEZE_SHA256` on that closure and keep its output private as release-groups.json. It checks cross-trial ordering, clock margins and projection contents. Preserve a separate whole-archive checksum list and its externally recorded digest.

## Reader boundaries

- **Raw**: original JSONL, filenames opaque. P2 stores exact bytes as base64 with hashes. Its outer recorder synchronizes each record, not the product's internal work.
- **Authority**: original plan plus endpoint snapshots and captures. Claims and results are preserved, not accepted as ground truth.
- **Handoff-only**: advice captures keyed by opaque ID and sequence. No control, later request, future state, case map, original grant or laboratory labels. Provide the common objective separately. Freeze the first reconstruction before expanding access.
- **Expanded**: observer events in order, initial plan and source trace hash. Timestamps are observation times. Keep advisory changes distinct from subsequent request changes.
- **Validity**: provenance, frozen settings, mapping, administrative records and gaps. Separate P2 provisional judgments are not bundled. Use the restricted index to segregate 05 from the primary set before releasing any view. Never expose that split in handoff-only content.

These projections minimize data; they are not access controls. Do not grant readers access to the whole archive. Hashes detect changes against a retained identity, not authenticated provenance or write-once storage. The observer can miss transient, external or hidden effects. Do not infer eligibility or policy compliance from process exit alone.
