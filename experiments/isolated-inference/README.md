# Isolated inference · offline exchange

Can a small controller keep an experiment coherent even when its peer misbehaves? This prototype uses a deterministic fake peer. It runs **no language model**, starts no provider, and is separate from the Satori CLI.

Start with the [results](results.md) and [review corrections](review.md). The [frozen contract](contract.md) is the original test target, not a guarantee. In particular a process can die after a result becomes visible but before it acknowledges success.

## Reproduce

Run from this directory on Linux with Blood 0.0.25 and Python 3.10+ (standard library only). Use a disposable checkout and the normal local resource guard. Do not point the checker at an untrusted executable. It launches the supplied binary repeatedly with temporary directories and uses forced termination and file-size limits in child processes.

```sh
export RAYON_NUM_THREADS=1
(cd blood && blood build --release -o probe)
python3 -B validation/check.py "$PWD/blood/probe"
python3 -B validation/checkpoints.py
python3 -B measure.py "$PWD/blood/probe"
```

Append family IDs such as `C08 D07` to the check command for a focused run. The [main checker](validation/check.py) is an independent pipe peer. The [supplementary checks](validation/checkpoints.py) compile a throwaway **instrumented** copy under the system temporary directory. They deliberately pause at two specific publication points and inject a wrong digest into a follow-up. They require the reviewed source layout. No such switches are built into the normal binary.

The [timing smoke test](measure.py) preloads replies to measure local overhead only. Do not interpret it as an ordering test or inference benchmark.

## Read the experiment

- [Wire controller](blood/src/probe.blood): admission, correlation, quota assertions, reservation before send and ordered response handling.
- [Ledger](blood/src/ledger.blood): non-replacing publication, audit links, four-answer barrier and reconstruction of only the matching context.
- [Scenario index](verification.md): five hypotheses, 38 families and what cannot be concluded.
- [Trust boundaries](threat-model.md) and [decisions](decisions.md): why a scripted peer, what is trusted and where to stop.

A successful receipt records compliant **text exchange**, not factual correctness, authorization for subsequent work or payment settlement. Use only disposable invented inputs. No credential, account configuration, service installation or participant material is needed.
