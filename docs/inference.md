# Supervised inference · contract before dispatch

**Status: offline verification plus a separate [guarded one-turn pilot](supervisor.md).**
The commands here do not launch inference. Passing a protocol test does not
establish model quality, eligibility or cost. The live exit test remains open.

## Try the boundary without a provider

Build with `blood build --release -o satori`, then run from the repository root:

```sh
cd examples/export
../../satori preview
```

The preview is the proposed model input: one packet ID, two ordered header
lists and a fixed instruction. The packet must have an outstanding csv-diff
comparison, no pending effect and no embedded decision. Neither rows, paths,
owner records nor prior conversation belong in the brief. Header labels may
themselves be sensitive; review disclosure independently. The pilot handles
only plain, unique, identifier-like names on a first line up to 512 bytes,
not CSV quoting or arbitrary spreadsheets.

Copy the preview's packet ID into this simulated reply:

```sh
printf '%s\n' '{"packet":"REPLACE_WITH_PACKET_ID","claim":"moved","column":"id","before":1,"after":2}' | ../../satori verify
```

The verifier reassesses the packet, hashes the artifacts and checks the
one-based positions against both headers. A valid proposal establishes a
column movement, **not its cause**. The assessment remains incomplete. A stale
ID, false position, extra field such as decision or command, or unsupported
claim returns an error (exit 2). No report is written to the evidence, run
or owner store. Standard input is limited to 4 KiB. The verifier accepts a
claim about one column; it is not a proof that every difference was found.

## Admission rehearsal

`satori preflight` reads at most 16 KiB of simulated policy facts from stdin
in the same packet directory. For example, `echo '{}' | ../../satori preflight`
demonstrates the unknown-input hold. See [test inputs](../tests/inference.py)
for the typed schema and individual refusals. Times are UTC Unix seconds.
A policy pass requires the current packet, one remaining turn, a future
deadline, no cancellation or unresolved dispatch, isolated supervised Codex
with tools disabled, subscription billing with paid fallback disabled and
a complete nonempty list of windows. Every observation must be no older than
900 seconds, not future-dated, not reset and under 75% used. This conservative
pilot screen does not replace the installed shared workload policy.

The response **always** says hold. Even a policy pass proves only that the
supplied values meet the simulated policy. JSON supplied by a caller cannot
attest to a provider account, billing cap, actual isolation or available quota.
No preview, preflight or verification reserves an attempt.

## Transport check

From the repository root run `python3 tests/inference.py` for offline cases.
With a separately installed Codex CLI, `python3 tests/codex_probe.py` connects
the Blood probe to a real app-server over stdio in an empty temporary home
without inherited credentials. It relays only initialize and initialized,
then closes the connection. No packet, thread or turn is sent. This tests
protocol compatibility, not a network sandbox or authentication.

## Required controls and evaluation

1. Independently verify a subscription-only route with no paid fallback,
   fresh complete shared limits and the actual model. Recheck immediately
   before **every** launch, retry or continuation. Unknown means hold.
2. Require a distinct owner-approved inference allowance, deadline and
   cancellation gate. Never spend an exhausted export run's allowance.
   Establish a bounded runtime and response, tool denial and an isolated
   workspace with no owner store, run state, project files or ambient secrets.
3. Persist a dispatch reservation before sending anything. After a disconnect,
   require independent evidence of dispatch and spend or stay unresolved.
   Never retire a possibly billed request using the read-only probe rule.
4. Compare the supervised reply with deterministic results on this fixture.
   Record extra supported information, elapsed time, usage and corrections.
   Do not expand to other work if the harness adds no value. A proposal cannot
   approve itself, even if every reported position checks out.
