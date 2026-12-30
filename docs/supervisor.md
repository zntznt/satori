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
   individual cap, and live Codex windows below 75% usage. Both `check-route`
   and `supervise` require the top-level `ordinaryUsageAllowed` field in the
   rate-limit result to be the boolean `true`. A denial, missing field (even
   on older servers), null or wrong type stops the request before reservation.
   The pilot requires both `rateLimits` and `rateLimitsByLimitId.codex` to
   identify the same Codex plan and independently pass the safeguards.
   Compare primary with primary and secondary with secondary **within the
   same reply**: usage, duration and reset must match exactly, even below
   75%. Both secondaries may be explicitly null. One-sided omissions of
   individual caps, reached reasons or credit balances also block dispatch.
   Balances are compared as optional text, not parsed as money. Matching
   text does not prove credit availability or authorize usage. This check
   compares the Codex pair only, not other entries in the quota map.
   A successful route check does not authorize a later dispatch. Neither
   this permission nor the Fleet guard guarantees that no charges will occur.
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
  cumulative tokens for the fresh, single-turn thread. Repeated reports
  are not added. The total proves neither billing nor physical attempt count.
  Only a locally corroborated move without an observed veto appears under
  supported. This never authorizes acceptance.
  A missing meter is not zero spend. Raw provider messages are not archived.
- **included / not-sent:** operator settlement, not an automatic refund.
  All post-reservation states have zero remaining turns.

### When a result is withheld

The supervisor binds notifications to the expected thread and acknowledged
turn, including notifications received before acknowledgement. It retains
at most 64 KiB of compact fact payloads while waiting (64 frames including
the acknowledgement), then reads at most 512 further frames. The first
matching completion freezes the answer and cumulative usage. If completion
preceded acknowledgement, the supervisor checks the rest of the facts it
already buffered before writing a meter. They can disqualify a result, not
supply a missing answer or usage report. A conflicting answer withholds
support; a changed cumulative count or contradictory completion also
prevents metering. The supervisor does not wait for any more notifications
after both completion and acknowledgement. This is not a provider flush.

A matching model reroute, retry notice or other turn error permanently
disqualifies the answer. If completion and positive cumulative usage are
still reliable, the supervisor saves the meter with `supported: null`,
writes a short reason to stderr and exits 3. An ordinary unsupported answer
alone exits 0 with the same null field. After restart the ledger does not
distinguish those reasons. Missing or contradictory usage, broken framing,
failed completion or ambiguous binding leaves no meter and exits 3.
Neither outcome permits redispatch. Silence does not rule out transport
retries, and a retry notice does not establish an extra charge.

### Settlement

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
