# Wave 3 results · 2026-12-28

**Decision: advance to an environment qualification design, not live dispatch.** Two isolated writers produced a Blood controller and a Python peer from the [frozen contract](contract.md). Both independent reviewers then challenged the integrated program. The strengthened checker passed without changing the integrated Blood sources. One contract assumption was disproved; see [publication vs acknowledgment](review.md).

## Observations

| Property | Observation | Limit |
| --- | --- | --- |
| Admission | Invalid host assertions produced no start, and rejected readiness produced no turn. A failed file write did not leak a turn. | Mock assertions, not host policy. |
| Reservation | Competing processes produced one turn. Killing a process after dispatch prevented reuse. Exact reservation fields matched the outgoing payload and permit. | Same cooperative directory only. Durability ordering also relies on source inspection. |
| Uncertainty | After a reported meter but before done, termination left a meter, no valid completion, and a non-reusable slot. | Not independent settlement. |
| Continuity | Four completed initials permitted four correctly matched follow-ups in a different order. A failed fourth blocked every follow-up. Altered histories and crossed bindings were rejected. | No independent provider context exists here. |
| Correctness | The peer delivered “2 + 2 = 5” successfully. The receipt preserved that answer without judging it. | Intellectual correctness remains unevaluated. |

All 38 [families](verification.md) passed on the integrated binary. The first pass had weak checks, including a constant meter and an ostensibly malformed reply that was actually valid text. After review, the same 38 families included extra cases, including raw malformed protocol frames and varied token counts. Counts are not independent guarantees.

### Separate instrumented build: four checks passed

1. **Before send:** insert a pause after reservation. Cancel, resume and observe refusal without a turn; removing cancellation cannot reopen the slot. The normal build separately refused readiness delayed past expiry. Expiry itself was not injected between reservation and write.
2. **After link:** kill after linking the fourth marker, before staging cleanup. Replay refused. A fresh process synchronized, verified the complete records and reconstructed the fourth follow-up. This disproves the original assumption that every abnormal exit means no marker.
3. **Detector sensitivity:** deliberately hash only the question instead of the assembled follow-up. The peer rejected the reservation for precisely that error.
4. **Historical expiry:** an expired prior permit did not invalidate an already locked answer for a separately authorized follow-up.

These are tests of a disposable modified build, not hidden runtime options.

## Reproduction record

Codeboy, Linux x86_64, Blood 0.0.25. Fleet heavy slot, one compiler worker, up to two competing controller processes. Base revision `55d1cc8eb2c1e8a104c48c6223a61d1790b01d4879e53a95fd86e03690b86ac3`. Experiment inputs were explicitly included, not committed in the base revision. The snapshot digests identify worker archives, not the subsequent documentation.

| Fleet job | Snapshot SHA-256 | Result |
| --- | --- | --- |
| fleet-29b850a184c94be0 | `719717617889d3e6c63b97a9e9d89a41ea29c63dc876ca99f7c63f9a5f92b3cc` | Initial 38/38, exit 0 |
| fleet-52437d5c4fa54775 | `68c757acc4c109aaf6d3369b981be3c54b5cabe95f0f8c59072ff43d4eeea132` | Revised 38/38 and four checkpoints, exit 0 |

## Cost of the machinery

- Two Blood source files, 214 lines including comments and whitespace. No third-party runtime dependency. Python standard library for verification only.
- Revised run: release build 2.160 s, main suite 4.817 s including intentional waits. Executable 469,400 bytes.
- Five fresh process exchanges with preloaded replies: 55.918, 37.405, 16.196, 17.250, 14.815 ms. Median 17.250 ms including startup, pipes and local storage. Maximum child RSS reported by the Python harness: 19,712 KiB; process creation can contribute, so this is not an isolated heap measurement.
- Four durable publications per completed exchange (reservation, usage, receipt, marker). Each uses a synced staging file and directory sync. Example payloads occupied 375 logical bytes total, excluding permits, inputs and filesystem overhead. No physical disk write count inferred.

Reproduce via the [experiment README](README.md). These small synthetic runs do not establish production latency, cost advantage, live containment or reader performance.
