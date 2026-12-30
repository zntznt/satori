# Offline exchange v1 · frozen integration contract

Synthetic only. No actual provider, subprocess launch by controller, network, credentials, real quotas, or project data. Wire is a **teaching subset**, not Codex-compatible. One trusted local steward per private stable directory; files are regular, no symlinks. Controller: build in blood/ with blood build --release -o probe. Invoke probe ABSOLUTE_DIR REQUEST_ID with pipes for stdin/stdout. One canonical directory per reader. Independent processes cooperate via exclusive directory lock. No protection against a malicious steward, ledger rollback or copies. Approved inputs immutable during a run. Use lowercase hex SHA-256 of exact bytes. No BOM. Strict JSON object fields; order and whitespace immaterial except where hashing bytes.

## Admission and continuity

REQUEST_ID is exactly i1..i4 (initial) or f1..f4 (follow-up). Each has files ID.json and ID.txt in DIR. UTF-8 text 1..4096 bytes. ID.json (max 4096):
```json
{"reader":"r1","id":"i1","input":"<digest of i1.txt>","model":"mock-v1","host_ok":true,"quota_ok":true,"included":true,"expires":2000000000}
```
DIR/reader.txt contains the exact reader string without newline (1..32 ASCII lowercase letters/digits). File name, id, reader and digest must agree; require exact model, all three true, Unix seconds now < expires. DIR/cancelled blocks. Approved text is the entire selected case: foreign text added later fails its digest. No semantic detection of contaminants in an already approved brief.

No new start if ID.reserved or ID.receipt exists. Initial input is exactly iN.txt. fN.txt is approved question. Follow-up requires all four complete initials for that reader. Verify their immutable records against permits, input bytes, answer bytes and reservation/receipt integrity. Never trust a swapped or edited record. Bind fN only to iN. Construct input as JSON **string encoding** of array [original case text, matching locked answer, question] (compare decoded values). Do not transmit other history. Expiry applies to new dispatch, not prior answers.

## Wire

One compact JSON object per line with LF, max 16384 bytes including LF. Controller output lines below, simulated provider replies via stdin. Flush immediately. Gate A checks above before any output. Gate A failure: nonzero, empty stdout. First output:
```json
{"type":"start","model":"mock-v1"}
```
Gate B requires exactly this response:
```json
{"type":"ready","model":"mock-v1","isolated":true,"tools":false,"thread":"t1"}
```
Recheck cancellation and expiry. Durably publish nonreplaceable ID.reserved, syncing file and directory **before** writing any turn. Reservation binds reader, id, permit digest, outgoing content digest. Recheck expiry and cancellation immediately before turn. Only second output:
```json
{"type":"turn","thread":"t1","turn":"u1","input":"..."}
```
Then accept solely this sequence. Fixed synthetic correlation labels local to this pipe. No extra events before done; done closes observation (no waiting for EOF).
```json
{"type":"final","thread":"t1","turn":"u1","text":"answer"}
{"type":"usage","thread":"t1","turn":"u1","tokens":17}
{"type":"done","thread":"t1","turn":"u1","model":"mock-v1"}
```
Answer nonblank UTF-8, at most 4096 bytes, tokens integer 1..1000000. A structurally legal answer can be factually wrong. A partial, unknown, malformed, wrong-id, substituted, missing, duplicate, reordered or oversized frame before completion fails closed. External driver enforces wall deadline by killing stalled controller. No automated retries.

## Records

Success: exit 0, no more stdout. ID.receipt JSON contains at least reader,id,answer (exact text),tokens (number), reservation (digest of ID.reserved bytes). A separate ID.lock holds digest of exact receipt bytes (no newline); publish last. Sole durable accepted result = verified trio. Lock here means integrity marker, not mutex. Never overwrite. Record no private reasoning. Reported usage is not settlement. After possible transmission failure, nonzero or externally killed, keep reservation, no valid lock, zero retries, reconcile. Preserve valid usage already observed in ID.usage (decimal integer, no newline) before accepting done; missing means unknown, never zero. No refund or settlement command. Never return accepted result on pre-existing partial records. Tests use clean scratch directories.

## Test integration

Python 3 standard library independent black-box driver under validation/, entry python3 validation/check.py /absolute/path/to/probe from experiment root. Each test family A01..D08 reported by ID, exit nonzero on failure, cap concurrency two. External expectations never consumed by controller. No production CLI changes. See README for scope, implementation notes and residual risks.
