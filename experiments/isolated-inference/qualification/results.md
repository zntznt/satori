# Wave 4A Stage 2 · 2026-12-28

**Advance to independent offline review, not live startup.** The integrated Blood program passed all 40 synthetic [families](verification.md). No real host isolation, login, quota, price, model-visible context or cleanup was verified. No inference was requested.

## What changed our confidence

- A scripted host or account denial can stop the exchange before the first frame. An expired preflight is inconclusive. A missing isolation acknowledgment is unknown; null is invalid; an explicit false contradicts the requirement. A well-formed mismatch can support a negative report where a broken exchange leaves no completed result.
- The competing caller could not reuse the reservation. Interruption during startup or while waiting for EOF did not reopen the slot. A discarded success acknowledgement did not erase a completed record. Corrupting its marker prevented use. This tests neither power loss nor the exact link-to-sync interval.
- A label edit left qualification current. Changing configuration made it stale. Restoring the original candidate and withdrawing a host fact also left it stale. Inspection preserved the original three files in all five measurement trials. Qualification never granted authority.
- The most important unanswered question is **who can supply trustworthy independent observations**. The same fixture writer can fabricate all three sources. Hashes bind bytes, not reality. A future observer must establish source independence and lifetime, including cleanup after controller death. Also review whether the aggregate protocol finding is too coarse to explain failures.

## Reproduction record

Three independent writers used the same frozen [contract](contract.md) and [amendment](contract-amendment.md). Contract SHA-256: `d7fd453eee0e713a159e45d6143770445c80d6dc7d5e1f51ff99b42ad8d8ce33`. Amendment: `b524b58cdb3bc692434681d23624566b7986a6305bbf3cd33f5e6b878c6141ab`.

Codeboy Linux x86_64, Blood 0.0.25, base `55d1cc8eb2c1e8a104c48c6223a61d1790b01d4879e53a95fd86e03690b86ac3`. Uncommitted experiment sources explicitly included. Archive hashes identify the submitted snapshots, not this subsequent write-up.

| Job | Snapshot SHA-256 | Outcome |
| --- | --- | --- |
| fleet-6a2a689181634268 | `6321c9992c6d1ae0937a9c2df7f2e74049951fe50f3626b506315ecb46828111` | Cancelled in queue. Separate integrated blood check rejected eight lowercase @std.json attributes as unbound. No runtime results. |
| fleet-b1220018b8144224 | `678a7875bc69d2921234d8e04a00e20b1d85825dbd4095a57772b10f9a9ecca6` | Corrected to @std.Json, integrated check passed locally. First executed release suite 40/40 and measurement passed, exit 0. |

## Local cost

One compiler worker, at most two concurrent controller children. Four Blood source files, 369 lines including comments and whitespace. Release build 5.545 s; suite 2.846 s; executable 555,416 bytes. Each completed measurement wrote 897 logical bytes in reservation, report and marker combined, excluding inputs and filesystem overhead.

Five fresh, preloaded synthetic exchanges: 22.340, 30.084, 33.161, 15.301, 9.418 ms. Median 22.340 ms including launch and storage. Measurement driver maximum child RSS 19,968 KiB (includes child creation and inspections; not isolated heap). These are not live startup costs or a performance comparison.

See [reproduction](README.md) and [Stage 3 questions](verification.md).
