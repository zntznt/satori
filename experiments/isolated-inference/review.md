# Review record · offline exchange

The writers received identical copies of [v1](contract.md), SHA-256 `c8d1754c75eb4d545d1a8d7a3e458338a9b6ac7acea189a84a7d3beeaeeec12d`. Its text is preserved. Two independent reviews examined the integrated implementation: reliability (R1) and experimental integrity (R2).

## Contract correction proposed after review

**Publication and acknowledgment differ.** The last sentence on post-send failure in v1 cannot hold for every process death: a process may publish the lock marker and die before returning. This is a specification defect, not a reason to overwrite or delete the marker.

Use the following interpretation for reconciliation, subject to adoption:

1. Before reservation, a failed admission cannot have emitted a turn. After reservation, no retry on this slot, regardless of process status.
2. Before the final marker is linked, the slot is spent but incomplete. Keep any measured usage; do not use the answer.
3. Linking the final marker makes the local result visible. An absent or unsuccessful acknowledgment after that point does **not** establish absence of a result. Recovery must take the same directory lock, sync the directory and revalidate the reservation, receipt, usage, marker, identity and input binding before consuming that result. The prototype does this for initial records during follow-up construction. It has no general inspection command for final follow-ups.
4. A normal zero exit follows publication and directory sync. This does not establish independent economic settlement. Unverifiable records remain held. Hard-link publication and SIGKILL observations are not power-loss guarantees.

**Deadline.** The final eligibility check is just before the local write attempt. It does not guarantee all bytes have arrived before expiry, eliminate scheduling races after the check or cancel an accepted operation.

## Findings and controls

| Finding | Resolution or limitation |
| --- | --- |
| R1: termination between marker link and acknowledgement | Preserve the counterexample. Use the separate checkpoint experiment and the proposed correction above. |
| R1/R2: reservation was only checked for existence | Decode and compare reader, slot, exact permit digest and digest of the actual outgoing input, before interpreting nested JSON. Inject a wrong digest into the disposable build. |
| R2: B08 accepted text that was not JSON | Keep that positive control: text is legal even if unusable downstream. Also send malformed, duplicate-key, invalid UTF-8 and overlength terminal frames after observed usage. |
| R2: constant token value could hide broken metering | Vary admitted counts, test invalid numeric types and range, kill after usage before completion. |
| R2: expiry test was after dispatch | Also expire while waiting for ready, and inject cancellation at the final check in a disposable build. No claim of atomic expiry and write. |
| R2: sequence interruption was only a pause between calls | Kill the fourth process after dispatch. Check that all four follow-ups and replay refuse. Test historical expiry separately. |
| Implementation: ordinary trimming missed Unicode whitespace | Check every character; cover a whitespace-only response and both sides of the multibyte byte limit. |

## What remains untested

- The pipe transcript cannot prove ordering of filesystem syncs. Review the file-sync → link → unlink stage → directory-sync sequence in [ledger.blood](blood/src/ledger.blood) and the reservation before write in [probe.blood](blood/src/probe.blood). Tests inspect files at message boundaries. No storage fault model beyond the listed injections.
- No provider protocol, hook inventory, billing, authentication, real tool confinement, true semantic answer validation or reader performance is tested. The initial grant and subsequent question are trusted inputs; the follow-up reservation records the dynamically constructed content, not a separately signed approval of its full text.
- One local directory lock serializes all slots while waiting on the peer. The caller must enforce a deadline. No independent revocation during a blocked write.
