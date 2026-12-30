# Wave 4A · offline startup qualification

Can Satori distinguish **“the transcript matched”** from **“the environment was isolated”**? This lab makes the distinction executable. It does not provide an isolated inference environment.

Read the [results](results.md), [requirements](requirements.md) and [test index](verification.md). The [contract](contract.md) and [publication correction](contract-amendment.md) were shared before implementation. The [protocol](protocol.md) is intentionally smaller than a real server's. Do not substitute a live peer.

## Reproduce

In a disposable copy of this directory on Linux with Blood 0.0.25 and Python 3.10+ standard library, under the normal local workload guard:

```sh
export RAYON_NUM_THREADS=1
(cd blood && blood build --release -o qualify)
python3 -B validation/check.py "$PWD/blood/qualify"
python3 -B measure.py "$PWD/blood/qualify"
```

Append family IDs such as `QP02 QL07` to the checker command to focus it. Only supply the trusted lab binary: the checker launches it repeatedly, sometimes concurrently, and intentionally kills stalled children. Fixtures are invented and temporary. No credentials, project contents, model, external service or network required.

## Follow one attempt

1. The [controller](blood/src/controller.blood) locks a private directory and binds an attempt to exact input bytes. A [reservation](blood/src/ledger.blood) consumes its local slot before any simulated start.
2. The [profile](blood/src/profile.blood) requires host and account findings before the [adapter](blood/src/adapter.blood) can write to the fake peer. A negative preflight can finish with no frames.
3. A complete exchange and scripted teardown allow assessment. A broken exchange leaves a spent attempt without a completed assessment. Never automatically retry.
4. Inspect the original assessment separately from whether it still applies. Even **qualified / current** has **authority: none**. This is a report about a completed observation, not a running session.

The [peer](validation/check.py) checks ordering and outbound bytes. The [timing script](measure.py) preloads input and separately checks revision behavior; it is not a second protocol oracle. Neither is part of the production CLI.
