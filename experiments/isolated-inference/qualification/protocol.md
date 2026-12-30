# Startup adapter · deliberate differences from Codex

The [frozen projection](contract.md) borrows names from [Codex 0.180.0](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/README.md#isolated-dynamic-tools-experimental). It is **not compatible with a live server**. Its designated peer is a synthetic test driver. The binary speaks through pipes; it has no business launching another executable.

| Protocol observation | Why inspect it | What it cannot establish |
| --- | --- | --- |
| Fixed initialize reply | Detect an unexpected synthetic identity before sending the rest | Actual executable digest or host policy |
| Isolated and ephemeral acknowledgments | Distinguish an explicit match, a contradiction and missing evidence | Absence of managed hooks or server persistence |
| Empty instruction sources and requested empty tools/environments | Inspect local context declarations | Actual model-visible context or host filesystem access |
| Provider, model, reasoning effort, service tier | Reject substitutions and ambiguous missing fields | Billing, usage or actual inference settings |
| One matching thread notification and reply, either order | Correlate the observation | Future behavior or lack of unreported work |
| End of input and separate cleanup assertions | Detect extra bytes and represent lifecycle evidence | OS-level shutdown, descendant termination or external effects |

## Deliberate restrictions

Exactly three client message types: initialize, initialized and thread/start. Fixed texts are part of the synthetic startup request. No experimental assignment, account read, login, turn, review, continuation, tool response or retry belongs here. This proves nothing about background activity in a real server. A client with this outbound vocabulary is not a host sandbox.

Only the fields in the contract exist in the synthetic peer. The real schema is larger. Thread and request identifiers, platform, paths, model, client name, version and effort are synthetic pins. Unexpected notifications (including early or trailing events) invalidate the exchange, not silently disappear. Requiring peer EOF before assessment is a test framing choice. A real adapter would need a separately reviewed close/drain handshake, independent lifetime guardian and redaction rules.

## Remaining design question

The current boundary returns one aggregate observation, not every raw startup property. This reduces coupling and retained data but sacrifices detailed explanations. An investigator cannot tell which of two mismatched settings failed from that summary alone. Review whether typed property observations are necessary before any live adapter. No general provider abstraction is justified by this experiment.
