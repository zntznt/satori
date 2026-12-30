# Minimal Blood implementation proposal

Two independent changes for the local pilot. Neither is authorized here. The implementation plan should begin with A alone, using new synthetic cases, never the sealed trials.

## A · Tell a human what a fresh request could do

**Reader assumption:** an authorized successor sees the full JSON but may not have the private plan or decision store. They decide whether to ask the operator to request another generic step. If a downstream program needs to select operations, stop: prose is not a machine API. First inventory exact-string consumers and examples.

Change the missing-fixture branch of [handoff.blood](../../src/handoff.blood) lines 33–76. Keep the response shape, fixture marker, null assessment, history and allowance. No new I/O, claims, plan edits or private owner-store access. Reuse restored history; under the two-slot cap, one completed missing result plus unspent allowance identifies the possible fallback stage, not eligibility.

1. Keep invalid history, unresolved claim, drift, invalid packet and pending-effect precedence. Do not turn an error into advice. Do not invite a step when exhausted, expired, paused or stopped. Explain the controlling constraint without promising that fixing it suffices.
2. With no completed attempt, do not offer headers. A primary attempt can cost a unit even if it discovers absence. Unspent does not mean eligible.
3. After the first linked missing result, still absent, unspent and no stronger blocker, consult the existing permission. If denied, state that full work requires restoration and headers are not authorized. If permitted, use conditional wording such as:

> Full comparison needs the pinned fixture. No current assessment. Waiting spends nothing, but time and availability can change. A fresh step can spend the last attempt. If the fixture is still absent and the step qualifies, the plan permits checking only the first lines, even if they turn out to be unusable. If the pinned fixture returns first, full comparison takes priority. Request a step only if either use is acceptable. Eligibility is checked again.

This describes a choice, not the study's preferred ranking or a promise to reserve capacity. Keep verified-fixture advice and the distinction between assessment and authority. Do not parse or persist this text as an instruction. The adjustment can ship without changing how requests spend.

## B · Optional check for restoration, independent of A

**Proposed scope:** a later primary after a recorded missing-fixture finding, not all primary requests. A warning is neither a prerequisite nor a veto. A fresh worker has no reliable warning record. Use the same gate with or without prior advice.

In [recovery.blood](../../src/recovery.blood) lines 121–173, keep the lock, restore and reconciliation before dispatch, replay and capacity guards, expiry, pause, existing packet binding and expected-pin assessment. At resumed task selection:

- Confirmed absence: preserve current fallback branch. No permission means no charge.
- Present: verify **only the fixture identity**, using the bounded no-follow fingerprint in [satori.blood](../../src/satori.blood) lines 132–135. Match selects primary. Mismatch returns a hold (exit 0), with no fallback, claim, result or decrement. A failed check is unknown, not mismatch or absence; return an I/O error (exit 2) without a claim. Verify the implementation can distinguish absence from lookup failure before adopting this gate. Do not reuse the handoff's empty-digest substitution.
- Check pause and expiry again immediately before publishing. Keep exclusive claim publication, sync and existing post-commit guards. Re-read actual inputs in observation; never reuse a precheck as execution evidence, switch tasks mid-attempt or refund a committed claim. Restore and reconcile on uncertain publication; an error exit alone cannot establish whether a claim exists.

**Consequences that need approval:** up to 8 MiB of extra reading per present return under lock, repeatable without spending attempts. A wrong fixture can now stop the request before a simultaneous unreadable export leaves an unresolved charge. A rejected ID has no claim: resubmission is a new evaluation and could spend on headers if the fixture disappears again. If stable rejection semantics or a hard bound on validation cost is required, defer this change. Do not add a journal by default.

Initial primary discovery stays chargeable, **including initial fixture drift**. Export checks reached after commitment remain chargeable. The run lock serializes cooperative requests, not outside file writers. Require stable inputs during a step; a late arrival after header selection is not automatically rechecked. This proposal offers no atomic snapshot or external billing guarantee.

## Change boundary

Potential future edits: A in handoff.blood, B in recovery.blood, corresponding cases in [tests/recovery.py](../../tests/recovery.py) and explanations in [docs/recovery.md](../../docs/recovery.md). Keep product code in Blood. No grant/claim schema changes, new background process, persistent warning, inference integration or new authority path. Review each change against [the matrix](verification.md) separately.
