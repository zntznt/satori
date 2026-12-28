# One supervised Codex turn · Linux pilot

**Experimental. The live path can consume subscription usage.** Only the
bundled export example is eligible. No daemon, retry, continuation or second
turn. A successful route check is not permission to dispatch.

## Check without spending a model turn

Build from the repository root with Blood 0.0.25 and run:

```sh
blood build --release -o satori
python3 tests/supervisor.py -v
bash scripts/supervise check-route gpt-6.3-astra
```

Tests use synthetic protocol frames. The optional last command uses your
local Fleet guard and an authenticated Codex app-server. It creates a fresh
ephemeral thread and checks the route, but sends no prompt or turn request.
Exit 0 indicates the live checks passed at that moment. Recheck on dispatch.

Use a trusted installation of Fleet, Codex (protocol tested with 0.180.0),
Bash, GNU timeout, and a trusted PATH. The launcher connects the two stdio
streams, starts Codex in a new empty temporary directory with only HOME and
PATH inherited, forces ChatGPT login, and runs the Blood client under
`fleet agent codex`. The server retains access to the account. The isolation
boundary is the server's isolated-tools policy for the **model**, not a
container for the trusted server. Do not expose the ledger to other users
or untrusted programs. Never invoke the raw stdio client with untrusted
transport, fabricated Fleet state, or an unreviewed executable.

Blood requires an ephemeral isolated dynamic-only thread, empty dynamic
tools and environments, no inherited instruction sources, the requested
working directory and model, OpenAI provider, default tier, no approvals,
read-only sandbox and no workspace network. It rejects unexpected tool
items and never answers approval requests. The server itself must be able
to reach the provider. The only user payload is the [preview](inference.md).

## Before dispatch

1. Review the synthetic preview and compare its packet ID with the pinned
   ID in the controller. Never substitute project data. The one permitted
   model is pinned for this pilot; unavailability is a hold, not a fallback.
2. Inspect the actual signed-in account and shared usage. Stop if unsure
   about the route, available usage, additional billing or other sessions.
   The provider account must report an eligible personal ChatGPT plan,
   no available or unlimited credits, no spending restriction or additional
   individual cap, and live Codex windows below 75% usage. The Fleet guard
   is an additional check, not a guarantee against charges.
3. **Independently verify that automatic credit purchases are off or
   unavailable.** This is an operator attestation, not a field verified by
   the rate-limit endpoint. Do not alter billing settings for the test.
   If a provider-enforced cost cap is required, do not run this pilot.
4. Only after explicit approval, create one private directory (0700) outside
   the repository, packet, run and owner store. Put a single `permit.json`
   there. Use an absolute path with no trailing slash. The example below
   cannot authorize a turn as written.

```json
{
  "request": "export-pilot-01",
  "packet": "COPY_THE_REVIEWED_PACKET_ID",
  "model": "gpt-6.3-astra",
  "expires": 0,
  "automatic_reload_off": false
}
```

Set expiry to a Unix timestamp at most ten minutes ahead. A true reload
attestation means the operator actually checked the setting. Never copy a
permit to retry. The directory, not a central account registry, is the unit
of exclusion. Use one directory for this assignment across all processes.

## Dispatch and inspect

From the repository root, with `ledger` set to the trusted directory:

```sh
# LIVE — only after all checks above
(cd examples/export && bash ../../scripts/supervise supervise "$ledger")
./satori turn-status "$ledger"
```

Create a file named `cancelled` in the directory to block admission.
Cancellation and expiry are checked before sending, not guaranteed to stop
an already accepted turn. The launcher bounds client and server lifetime
to 80 and 90 seconds respectively, not provider-side work or token charges.
After any interruption inspect status, never resubmit automatically.

- **not dispatched:** no committed dispatch found in this trusted ledger.
- **reconcile:** a durable dispatch exists. The reservation was synced
  before sending. It binds the permit, brief, timestamp and thread. A
  disconnect can leave it uncertain whether a billable turn started.
- A meter binds the dispatch to a completed turn and provider-reported
  total tokens. A corroborated move is reported under supported; otherwise
  it is null. Neither proves the underlying cause or authorizes acceptance.
  A missing meter is not zero spend. Raw provider messages are not archived.
- **included / not-sent:** operator settlement, not an automatic refund.
  All post-reservation states have zero remaining turns.

For settlement, independently reconcile the thread, time, turn and usage
against provider records. If unresolved, leave the hold. Otherwise save a
nonempty, redacted record in `provider-evidence` (up to 64 KiB), and use
`./satori settle "$ledger" DISPATCH_DIGEST included` or `not-sent`.
The latter is forbidden if a meter exists. The operator is responsible for
the truth and provenance of this record. Blood binds its exact bytes, checks
for conflicting settlements and never reopens the slot. Local files are not
tamper-proof against the account that owns them.

A model result still needs a comparison with deterministic column inspection,
including elapsed time, tokens and corrections. Do not expand the pilot on
the basis of a handshake or fixture responses.
