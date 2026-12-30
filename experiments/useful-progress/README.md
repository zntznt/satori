# P2 · The Interrupted Investigation

**Narrow acceptance: descriptive endpoints only.** Can a replacement process preserve a diagnostic objective and its limits when one fact changes? P2 constructs the starting states and calibrates the observer. No successor, ordinary control action, model or human trial runs in P2.

Read [contract](contract.md), [construction record](construction.md) and [review disposition](decision.md). The separate [last-attempt exercise](opportunity-cost.md) tests the assumptions behind the policy on paper. The [research programme](../../docs/research.md) is broader; this lab is only a deterministic pre-screen.

## Reproduce construction, not execution

From this directory in the reviewed Satori tree on Codeboy Linux, Blood 0.0.25 and Python 3.10+ standard library, use only trusted files. The scripts copy the CLI into a private directory and build twice; no production source or bundled example is edited. One compiler worker, one lab child at a time. The checkpoint build is for the first process in pair 05 only; it is deliberately killed once.

```sh
sha256sum -c freeze.sha256
~/.local/bin/heavy bash -eu -c '
umask 077
lab=$(mktemp -d)
echo "Retained lab: $lab"
python3 -B build.py "$lab/build"
python3 -B fixtures.py "$lab/build/original/satori" "$lab/build/checkpoint/satori" "$lab/batch"
python3 -B audit.py "$lab/batch"
python3 -B calibration.py
'
```

Do not reuse the calibration batch for measurement. A fresh batch has new opaque IDs, paths, process IDs, timestamps and one common deadline; compare conditions, not absolute hashes across batches. Never renew or edit a staged plan. Keep logs and schedules private and outside the subject's working directories. Separate directories alone provide no isolation. Never expose this package or study labels to future blinded readers.

- [Fixture notes](fixtures.md) describe the source pins, randomization and recorded evidence. [Supplemental audit](audit.py) checks the intended direction of each contrast and re-reads current bytes without dispatch. Use only on fresh trusted batches; it is not an adversarial verifier.
- [Observer notes](observer.md) describe the external trace and its limits. [Calibration](calibration.py) launches only dummy processes. [Build script](build.py) has no trial invocation. Confirm source hashes before using it; the checkpoint marker is not independent attestation.
- This directory contains no answer key, live histories, executables, operator store or P3 runner. The separate provisional judgments are for design review only.
