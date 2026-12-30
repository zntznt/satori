# Stage 4 · evidence · 2026-12-28

Four isolated sessions: L froze the contract; M wrote Blood and N wrote verification independently; O challenged a copy after integration. Local Linux x86_64 under Codeboy's native heavy lock; one compiler worker, at most two concurrent lab children. Base 55d1cc8. Candidate manifest [SHA-256 list](evidence/candidate.sha256) hash 91ff24ec41af0c550a25a0a2f64facafb36163bb69715f7b71dc30f02e5ad9ed. It covers the reviewed implementation and validation inputs, not this write-up. V2 release binary SHA-256 0ae3a5075220c8baf6912f00aa9c67894bdb5a6f0bbe41537b1a5728ae8283b3. Negative control used the retained, hash-checked Stage 3 v1 binary (68fc239a4dbde2b2e75632b414f2cf263b9797d6cbe367c63a8c678547796335).

| Evidence | Observed result |
| --- | --- |
| [V1 negative control](evidence/v1.txt) | 16/34 v2 probes failed as expected. Nine missing cutoff fields; three framing differences; cancellation, permit and pre expiry during identity wait still produced traffic; v1 read its own report. Not 16 separate defects. |
| [Baseline families](evidence/families.txt) | 40/40, same IDs with stronger assertions. |
| [Focused controls](evidence/probes.txt) | 34/34. Both early schedules detected; all three invalidations during identity wait prevented later sends. Partial input required external SIGKILL. V2 refused v1 inspection and replay. |
| [Publication matrix](evidence/publication.txt) | 32/32 including 22 SIGKILL stops. Archived v1 matrix failed exactly two revised rows. In v2 expired pre before report link and expired post before commit both left a spent reservation and uncommitted report. Run and inspect refused; replay blocked. |
| [Timing smoke](evidence/measure.txt) | Five preloaded exchanges; median 10.514 ms, 917 logical record bytes. Not a live performance benchmark. |

These counts overlap. The controlled premature sender challenges the **checker**, not a demonstrated premature send in the unmodified controller. The final send check is separately visible in the source immediately after initialized. Cancellation during commit staging, after the last sample, still yielded a historical qualified result with stale applicability. Neither wall time nor cancellation is atomic with publication.

No claim of host isolation, authenticated sources, cleanup after machine failure, billing protection or usefulness to an unattended operator follows. See [reproduction](README.md).

## Disposition

**Advance to the offline product-value checkpoint.** [Independent review](acceptance.md) found no blocking counterexample. All acceptance conditions above passed. The [packaged rerun](evidence/acceptance.txt) matched all 15 new wire cases and detected the premature single byte at all three read boundaries. The independent probe was added after candidate freeze; only its paths and assertions were adapted. Stage 4 closes this synthetic repair round, not the original reader isolation or live supervised inference gates.
