# Why this small experiment?

A post-run validator can check an answer, but cannot stop a second transmission. The question here is whether a small deterministic controller adds a meaningful pre-send boundary. The evidence is the actual pipe transcript and durable records, not the controller's own description of what it did.

| Choice | Alternative | Reason and tradeoff |
| --- | --- | --- |
| Separate Blood executable | Extend the production CLI | Preserve the existing single-fixture supervisor and avoid inheriting its CSV semantics. Two implementations can drift; do not reuse either blindly. |
| Line protocol and independent black-box peer | One self-checking simulation | The observer counts real start/turn frames independently. Fixed event order deliberately excludes provider-specific interleavings. |
| One directory per reader, one slot per request | Distributed registry | A local lock and immutable publication suffice for the cooperative case. No global exclusion across copies. |
| Explicit four-answer barrier, then scoped reconstruction | Keep a persistent conversation | Makes cross-case data transfer inspectable. This tests the proposed mechanics, not whether a particular interaction design improves reasoning. |
| Retain synthetic text plus receipt | Digest only | A digest cannot reconstruct an answer. Private storage and retention need separate design for sensitive use. |
| Checked assertions about mock readiness | Launch a real sandbox | Keeps the experiment offline. No evidence about deployed host isolation follows. |

## Interpretation

A response can be structurally valid, reported as metered and factually wrong. A perfectly intelligible answer from a nonconforming exchange is not a valid sample. A stalled exchange may have consumed resources. Keep execution, conformance, content, evaluation, authority and settlement distinct.

A simpler runner that independently demonstrates the same pre-send and recovery properties would remove the need for a dedicated adapter. No provider abstraction, permanent daemon, scheduler or new public CLI command is justified here.
