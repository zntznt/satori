# 5D.4 — Offline coding acceptance, 2026-12-29

**Pass for the fixed local adapter. Hold for live dispatch.** A fresh
Linux x86-64 release build with Blood 0.0.25 matched the installed binary
byte for byte. No provider, subscription, real account or credentials were
used for the worker. The production CLI still rejects live dispatch.

## What the run demonstrated

The interactive test removes the candidate line from a disposable copy of
Satori. The fixture waits for the actual request before constructing an edit
to restore that line. This tests orchestration, not model quality.

1. The approved terms matched the saved consent, source, packet and driver.
   The five setup messages matched the expected fields and values. Exactly
   one turn followed. Its payload and schema digests matched the reviewed
   terms, and the hash of the emitted request matched the durable reservation.
   Neither the private path nor an owner-only marker appeared on the wire.
2. The job stayed private until a separate simulated usage record matched.
   The resulting proposal restored the known file byte for byte. The
   original test checkout did not change. No verification or merge was
   authorized. The verification suite below uses its own disposable cases.
3. A fresh production process reported one spent launch and one spent
   turn. Replaying the driver, simulated collection and production status
   checks did not change job bytes or replace files. Production refused
   synthetic settlement commands. The denied preflight emitted nothing
   and left the job inventory unchanged.
4. Other cases covered concurrent dispatch, cancellation during blocked
   reads and writes, supervisor death, lost delivery, stale evidence,
   conflicting usage, damaged proposals and interrupted review publication.
   These are controlled cases, not proof against every failure.

**79 tests passed** under the native heavy lock: adapter 19, admission 8,
dispatch 10, native 10, supervisor 27, verification 5. Adapter checks
included top-level request fields against the cached 0.180.0 schema.

## Reproduce

From a trusted Satori checkout with the release binary built, under the
local build lock, use an empty private directory outside the checkout.
Use the matching cached schema directory for the optional field checks
as described in [worker dispatch](worker-dispatch.md#contract-and-offline-evidence).

```sh
set -eu
umask 077
tmp=$(mktemp -d)
export SATORI_BLOOD="$(readlink -f "$(command -v blood)")"
export BLOOD_CC="$(readlink -f "$(command -v clang)")"
blood build --release -o "$tmp/rebuilt"
cmp ./satori "$tmp/rebuilt"
sh tests/build-codex-driver "$tmp/client"
SATORI_TEST_DRIVER="$tmp/client/driver" SATORI_TEST_PROOF="$tmp/proof.json" \
    python3 -B tests/codex_adapter.py -v
for suite in admission dispatch native supervisor verification; do
    python3 -B "tests/$suite.py" -v
done
cat "$tmp/proof.json"
```

## Recorded interactive result

The digests identify this run, not a promise that another source snapshot
will produce the same values. The 120 tokens are fixture data.

```json
{
  "mode": "offline",
  "frames": 6,
  "request": "37c76a0458cd5860c80e3ad04539957cb08d5c1a4e0df6c931b9c1d0f0d3304a",
  "payload": "5536ed93edfb9fafebee6581ae39998ccbd4acffaae30671bc18f7e88d882ab9",
  "proposal": "3a94a9f642feddcc4c54cfb47eebdebad29ba84743941c8da4beab056e76c8f8",
  "base": "c4d6205d3c9b7bb55c5ad735b04208371e1b65d350e665f607eb78feaf28a9b3",
  "candidate": "1cd24f7564d644faa2e333b04a287258d3f5bfa6a73637402090f732117fafec",
  "status": {
    "status": "turn_reserved",
    "process": "simulated",
    "usage": "simulated",
    "reported_tokens": 120,
    "collection": "review",
    "provider_confirmed": false,
    "launch_spent": true,
    "turn_spent": true,
    "mode": "offline",
    "admitted": false,
    "retry": false,
    "next": "Offline review only. No provider settlement."
  },
  "driver": "2739688486f6704e653e6d8e260f13728183fbdfae8cad86a4b78644e0f215be",
  "release": "1a0e9e9d440ddc58ef7cd62b7b9c0b957847b475e85c0ded8e7ec11364f99595"
}
```

## Readiness decision

This shows that a bounded assignment can survive a session boundary and
leave one reviewable result. It does not show that an autonomous worker
can solve a novel task, coordinate across hosts or save owner time.

Before 5D.5, establish whether the intended route can supply **independent
per-turn evidence after disconnect**. Account-wide deltas and the worker's
own token report are insufficient. A real harness must also demonstrate
isolation from the owner ledger, bounded shutdown, current subscription
eligibility with no paid fallback, and explicit approval of that exact run.
The fixed offline adapter accesses the ledger and is not such a sandbox.
Until then, keep live launch disabled and use the existing manual workflow
for real proposals. Do not interpret this result as permission to send code.
