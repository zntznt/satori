# I11-J · local publication and recovery

**Oracle first.** Derived from contract.md §Controller interface and contract-amendment.md, not prior results. Under one cooperative steward in one private stable directory, regular files and unchanged inputs (except cancellation), a reservation spends an attempt, not a frame. A readable report is not a result. Only a verifiable commitment after locked entry sync can be inspected as a result. Lack of acknowledgement does not authorize replay. Current is evidence applicability, never authority. No live process, settlement, participant data, account access or remote traffic.

## Expected state machine

- Exclusive directory claim → entry sync → admission validation. Existing reservation, report **or** commit forbids another run. Invalid inputs before reservation / interruption before its link: no sends, no record; no automatic retry. A manually invoked fresh check can still reserve.
- Each publication P = private new staging file → write → stable file sync → hard link without replacement → unlink staging alias → directory sync (ledger.blood:33–43). Link establishes visibility, not proof of persistence. A stage alone is not a public name. On another publication only this private name may be removed.
- Reservation link onward forbids replay, even if killed before directory sync and no observed frame. Only after sync may passing admission and renewed launch checks lead to initialize, initialized, thread/start, exchange and EOF. Invalid/incomplete exchange or missing post → hold. Failed admission can skip wire/post and commit negative.
- Post read and findings → permit/cancellation check → P(report) → another permit/cancellation check → P(commit digest) → return (controller.blood:24–59). Evidence should be refreshed at publication; check/write gaps are not atomic.
- Recovery: run/inspect/explain all lock and sync on entry (controller.blood:62–71). Before commit link inspect/explain must refuse or hold, even with all report bytes. After link, even absent publisher sync/return, inspector can sync the surviving directory and verify. Check report digest, reservation digest, attempt and binding, permit, authority, assessment, post presence; compare evidence bytes, cancellation and deadline for applicability (ledger.blood:52–68). Not defense against a steward rewriting the chain.

## Reproduction

From j/ with the original snapshot at base/, run `sh build.sh` (Blood 0.0.25, native heavy lock, one Rayon worker), then `python3 edges.py > matrix.txt`. inject.py adds only named sentinel gates after the listed original lines in disposable instrumented/src. A selected gate unlinks its sentinel and waits until released or killed. The two wire stops use withheld input instead. Independent synthetic fixtures, raw contract frames, monotonic subprocess bounds. No automatic restart: each reentry is an explicit probe. Output prefix 0/1/2/3 means none / reserved / reserved+report / reserved+report+commit; stage shows surviving alias by inode. Script checks exact stdout prefixes, digest bindings, both inspections, no inspection mutation or spent reentry mutation (inode and bytes), and manual reentry after unspent stops. A second process competes at launch (run) and commit-link (inspect); a brief pending sample is supporting evidence, not proof of scheduling. No more than two children in the test.

Instrumented SHA-256 e621078b828f7d9a647210d1dd74a8aa38ff4eda765d898ab8fc5cf626f43235. Linux /tmp on tmpfs. See matrix.txt for 32 cases with explicit exit, frames, names, inspection and reentry. No changes to production or base.

## Failure matrix · observed

|Failure or control|Outgoing frames|Public prefix|Inspection / manual reentry|
|---|---:|---:|---|
|Kill entry after sync, reservation written or file synced|0|0|3 / 0, new run completes|
|Kill reservation linked, stage unlinked, directory synced, or before launch|0|1|3 / 2|
|Kill awaiting initialize reply|1|1|3 / 2|
|Kill awaiting thread reply, after accepted exchange, after post, or during report staging|3|1|3 / 2|
|Kill report linked to commit file synced inclusive|3|2|3 / 2, even if report says qualified|
|Kill commit linked, stage unlinked, directory synced or before return|3|3|qualified/current / 2|
|Missing post (run exit 3)|3|1|3 / 2|
|Pre contradiction (exit 0)|0|3|rejected/current / 2|
|Ignore successful status for recovery (simulated lostAck)|3|3|qualified/current / 2|
|Cancel after reservation sync / post / report sync (exit 3)|0 / 3 / 3|1 / 1 / 2|3 / 2|
|Cancel during commit staging (exit 0)|3|3|qualified/stale / 2|
|Permit expires after report sync (exit 3)|3|2|3 / 2|
|Pre expires before report link or post expires after report sync (exit 0)|3|3|qualified/stale / 2|

### I11-J-F01 · Refresh at publication — contract gap, medium

**Claim / expected.** “Refresh freshness at publication.” With a valid permit but now-expired pre or post, a fresh evaluation cannot report all satisfied; expect stale findings and inconclusive in this otherwise passing case, or no positive commitment. **Repro / evidence.** edges.py expirePre holds between ledger:39–40 during report staging; expirePost holds after ledger:42 for report, before controller:57. matrix.txt timestamps bracket report.until. Both commit all 12 satisfied, qualified, exit 0; both inspect qualified/stale with authority none. expirePermit at the latter gate instead exits 3 without commit. Controller:42–46 evaluates evidence before encoding, but :55 and :57 check only cancellation and permit via ledger:27–29. **Impact / disposition.** A historical positive can already be stale before its first public link or before the final eligibility check. Do not claim publication-time freshness. Escalate semantics to integrator; not a current-positive bypass. **Uncertainty.** If publication means the observation snapshot before writing, this is a specification ambiguity rather than a violation. The amendment accepts a non-atomic last check; the stronger concern is omission at the later explicit check, not atomicity. Pauses demonstrate possibility, not frequency.

### I11-J-F02 · Exclusive spending and recovery — supported, informational

**Claim / expected.** One consumed reservation, no replay or current partial result, surviving complete history despite lost return. **Repro / actual.** All 22 kill rows exited −9. Launch competitor waited then refused with no output. Commit-link competitor waited then read qualified after publisher death. Each linked-stage alias remained intact; no spent run rewrote bytes or emitted frames. At return the publisher never acknowledged; normal lostAck instead observes the status for logging but does not use it to infer recovery. **Impact / disposition.** Supported for the tested directory protocol. **Uncertainty.** Two contender schedules only; no conclusion about duplicated directories or uncooperative writers.

### I11-J-F03 · Local durability and cancellation — scope limit, informational

**Claim / expected.** Sync before acknowledgement, not atomic cancellation or guaranteed persistence merely from visibility. **Repro / actual.** Compare commit-linked vs commit-dirSynced kills and commit-fileSynced cancel. Both kills leave a recoverable record after locked sync; late cancellation after the last check allows exit 0 but makes inspection stale. Source orders directory sync before success. **Impact / disposition.** Never infer “not executed” from no acknowledgement. A sync error after link could leave a visible commitment despite an error return; this is source reasoning only. **Uncertainty.** No injected I/O failure, power loss, reboot, device flush, host cleanup or real guardian verification. tmpfs process kills establish neither physical persistence nor behavior across storage failures. Scripted reaped/clean facts are not proof of teardown.
