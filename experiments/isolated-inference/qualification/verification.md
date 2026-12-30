# Verification and independent review handoff

Each row lists eight family IDs in numeric order, 01 through 08. Families may exercise multiple cases. See [executable expectations](validation/check.py); a family count is not a count of independent guarantees.

| IDs | 01–04 | 05–08 |
| --- | --- | --- |
| QH | eligible / binding mismatch; unexpected config; files; peers | channels; binary; reaping; residue |
| QA | asserted subscription conditions; login denial; route denial; expired pre evidence | quota denial; unknown cost coverage; expired or cancelled permit; competing claims |
| QP | reversed reply order; omitted vs null isolation ack; model/provider; instruction sources | tools/network/tier; unexpected traffic; version mismatch; malformed or incomplete wire |
| QL | normal and replay; startup error; killed after initialize; silent peer | invalidation; no-turn detector controls; missing teardown or killed before EOF; new attempt |
| QE | missing fact; conflicting facts; wrong source; stale or revised evidence | changed config; display-only change; lost acknowledgement and damaged marker; no authority |

The peer compares requests against its own expectations, including trailing output. Forbidden-method controls mutate frames in memory, not a real connection. The race launches a contender after the first reservation, not a simultaneous scheduler proof. SIGKILL during a blocked exchange is real; QE07 discards the exit status after communication and **does not** kill during a filesystem sync. Stale inputs use scripted timestamps. No hardware fault injection or proof of global permit uniqueness.

## Stage 3: review before expanding scope

- Independently try to obtain a current qualification from malformed, incomplete, contradictory or stale evidence. Include duplicate fields, wrong sources, boundary timestamps and byte changes. Check whether a single protocol finding hides actionable reasons.
- Use a synthetic peer only. Challenge frame boundaries, withheld EOF, ordering, unexpected methods, read deadlines and cancellation between checks. Verify that the checker itself detects mutations.
- Examine publication and restart separately: stop a disposable instrumented build before and after each link/sync, inspect under lock, and test re-entry. Distinguish no record, held, visible, durable and acknowledged. Check the assumptions about one directory per attempt.
- For every real-world requirement identify who could independently observe it, when it expires and what remains unobservable. Keep provisioning, account inspection, startup, inference and spending separate.

Return reproducible counterexamples and a disposition for each claim. A false pass, replay, unexpected outbound method or unsupported claim blocks advancement. Even a clean review is not authorization for live work.
