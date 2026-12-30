# Wave 4A Stage 4 · startup qualification v2

**Accepted for offline use.** [Results](results.md) · [Independent acceptance](acceptance.md).
Offline synthetic experiment, separate from the production CLI. No provider startup, account check, model, network or participant material. A qualification grants no authority. Read the [v2 delta](contract.md) over the [original](../qualification/contract.md) and [amendment](../qualification/contract-amendment.md). Neither older experiment nor its [independent review](../qualification-review/README.md) is edited.

## What changed

- [Adapter](blood/src/adapter.blood): reject raw CR; allow ordinary horizontal JSON whitespace on input. Check cancellation and the earlier of pre and permit expiry immediately before **each** fixed output, including after waiting for identity. This does not interrupt a blocked read.
- [Controller](blood/src/controller.blood): sample findings at one integer-second cutoff. At the last eligibility check veto a positive commitment when its evidence has expired. A veto can leave a report but cannot reopen its reservation. A stale negative can still explain why admission failed.
- [Ledger](blood/src/ledger.blood): bind cutoff into the report. No guessed v1 timestamps or migration. Use the matching reader; spent records of either version block reuse. The assessment is historical; applicability is checked again at inspection.
- [Checker](validation/check.py): strict compact outbound checks, an independent queue check before releasing identity, and bounded reads. [Extra probes](validation/probes.py) synchronize a deliberately early sender before testing split and coalesced reads. Detection on these schedules is not proof of general causal ordering.

## Reproduce

Use Linux, Blood 0.0.25, Python 3.10+ standard library (assertions on), a trusted disposable copy of the three sibling experiment directories and a single guarded workload slot. No additional packages. On Codeboy from this directory use:

```sh
sha256sum -c evidence/candidate.sha256
(cd ../qualification && sha256sum -c ../qualification-review/baseline.sha256)
~/.local/bin/heavy bash -eu -c '
export RAYON_NUM_THREADS=1
lab=$(mktemp -d)
echo "Disposable builds: $lab"
cp -R ../qualification/blood "$lab/v1"
cp -R blood "$lab/v2"
(cd "$lab/v1" && blood build --release -o qualify)
(cd "$lab/v2" && blood build --release -o qualify)
python3 -B validation/check.py "$lab/v2/qualify"
python3 -B validation/probes.py "$lab/v2/qualify" "$lab/v1/qualify"
python3 -B validation/publication.py
python3 -B validation/acceptance.py "$lab/v2/qualify"
python3 -B measure.py "$lab/v2/qualify"
'
```

The [publication runner](validation/publication.py) inserts named stops in a temporary source copy and uses the [original J driver](../qualification-review/j/edges.py). It checks the 32 observed rows against the saved v1 matrix, changing only the expected pre/post expiry outcomes. The matrix also pins implementation-specific exit codes and file prefixes. SIGKILL tests use disposable children, not power-loss simulation.

Two intentionally failing negative controls: pass the v1 executable **twice** to probes.py, or run publication.py with `--matrix ../qualification-review/j/matrix.txt`. Check the reasons, not just nonzero status. Some probes have short timing windows; a missed window is not evidence of a controller defect. Never point this lab at a real harness.
