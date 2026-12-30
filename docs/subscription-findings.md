# Subscription feasibility decision — 2026-12-29

**Hold 5D.5. Build an owner decision handoff for manual work next.**
Neither personal subscription route demonstrated independent, final,
request-specific settlement after disconnect. This is a limit of the
available evidence, not proof that the providers lack internal records.
See the [bounded investigation](subscription-feasibility.md) and
[offline result](coding-validation.md).

Scope: read-only first-party documentation, cached Codex 0.180.0 schemas,
Claude Code 2.1.358 installation metadata and previously redacted local
findings. No account queries, inference trials, sign-ins, settings changes
or runtime edits. Plan, entitlement and effective configuration on the
owner's machines remain unverified. Documentation can change independently
of those versions.

## What the evidence supports

| Claim | Codex with ChatGPT | Claude Code with a personal Claude plan |
| --- | --- | --- |
| Native automation | Documented: [app-server integration](https://developers.openai.com/blog/codex-as-a-platform), [ChatGPT authentication](https://learn.chatgpt.com/docs/auth). Not proof of this account's eligibility or permission for a particular deployment. | Documented: [plan-signed-in print mode](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) draws on subscription limits. [Bare mode](https://code.claude.com/docs/en/headless) does not use subscription login. |
| Prevent extra spending | **Contradicted:** reload off alone guarantees included-only use. Existing credits can be used automatically after a limit; [purchases are separate](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business). No enforced per-turn included-only switch established for this route. | **Documented, not tested:** disabling [usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans) restricts that subscription to included use. This is account-level. It does not protect a run authenticated through a different [billing route](https://code.claude.com/docs/en/authentication), guarantee fixed settings or bound retries. |
| Before sending | The adapter can persist the [thread ID](https://learn.chatgpt.com/docs/app-server) with the reservation. The turn ID can arrive too late. | A caller can preselect a [session UUID](https://code.claude.com/docs/en/cli-reference). It is not a provider receipt. |
| After disconnect | **Verified schema:** [thread usage](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-protocol/schema/json/v2/GetAccountTokenUsageResponse.json) has model/token groups, estimates and optional native USD. No per-attempt finality, allocation of included vs paid usage or turn identifier in this response. | **Documented:** [client telemetry](https://code.claude.com/docs/en/monitoring-usage) can distinguish requests and retries; a server ID depends on receiving a response. [Session cost](https://code.claude.com/docs/en/costs) is a local estimate, not a subscription bill. |
| Independent operator record | A fresh backend read could corroborate a dedicated thread. Retention for ephemeral threads, delay, completeness and funding remain unknown. [Personal-plan support](https://help.openai.com/en/articles/20001730-support-for-chatgpt-and-codex-usage-on-personal-plans) cannot resolve individual task consumption. | No qualifying personal per-request provider lookup found. [Console analytics](https://platform.claude.com/docs/en/manage-claude/claude-code-analytics-api) concern organization-authenticated usage aggregated daily. Local export retention is operator-dependent; provider retention and final reporting lag for this use are unknown. |
| Work value | A proposal is reviewable without proving how a turn was funded. | Same. No comparative model-quality claim. |

**Scope matters.** Anthropic distinguishes end users signing in to the
unmodified native binary from a product intermediating credentials or
offering its own Claude login. Check the [distribution and authentication
conditions](https://code.claude.com/docs/en/legal-and-compliance) before any
integration. Headless support does not confer blanket permission. Changing
a wrapper cannot turn client telemetry into provider accounting.

**Prior observation, not repeated:** an earlier fresh Codex client queried
one active thread with known local activity and got no usable thread usage.
Delay, permissions and ephemeral retention were not resolved. The pinned
[handler](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/src/request_processors/account_processor.rs#L1354-L1444)
can collapse distinct lookup failures into absence. A null amount is not
zero. The [rate-limit protocol](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/src/protocol/v2/account.rs)
describes ordinary usage eligibility and a reserve capability on a read;
neither is a transaction binding the later turn to included funding.

## Failure walk-through

| Last reliable observation | Codex | Claude Code | Current decision |
| --- | --- | --- | --- |
| Setup stops before any assignment send | Local boundary proved in 5D.4 | Equivalent integration untested | Report no assignment only if locally proved. Do not infer zero setup usage. |
| Sent, no acknowledgement | Thread known; turn and acceptance unknown | Session known; server ID may be lost | Spend the local allowance; no resend. |
| ID received, result lost | Thread estimate may corroborate activity | Request event may corroborate activity | Funding and finality unknown; withhold. |
| Concurrent activity or retry | Dedicated thread narrows scope, not attempts | Attempt events can help if captured | Account deltas cannot isolate the turn. |
| Delayed, missing or conflicting record | No demonstrated final absence signal | Same | Preserve evidence, hold for review, never infer a refund. |

## One next build, not another simulator

Use one owner-selected real assignment through existing manual exchange.
Give the returning owner a single fresh-process decision view: objective,
actual diff, base freshness, worker claims versus verified facts, unresolved
usage and the next allowed action. Reuse existing status and handoff paths;
first check which facts already appear **before** verification is authorized.
No background inference, automatic verification or merge. Compare with a
timed manual control, count transfers and interventions, and ask whether
the owner can identify the decision within two minutes without the chat.
If the current path already suffices, record that result rather than build
another view.

**Conditional policy option, not approved:** if subscription-only routing
can be demonstrated, the owner could separately consider one permitted
submission, no automatic retry, and a permanent local debit plus stop on
ambiguity. This sacrifices capacity and leaves actual usage unresolved;
one submission is not a hard cap on provider attempts. It cannot satisfy
today's settlement rule. Never enable paid overages.

**Smallest evidence that would change the decision:** for an existing
completed non-sensitive job only, identify whether a provider-owned record
shows a matching pre-send identifier, final attempts and included versus
paid allocation after the client exits. A redacted field list suffices for
screening; no prompts, IDs, credentials or account screenshots needed.
For a separate spend-prevention review, confirm the effective native
subscription route and whether existing credits, reload and alternate
billing are unavailable. Do not change settings or run a new turn to find
out. Isolation, termination and specific owner permission remain separate.
