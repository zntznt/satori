# Construct the P2 batch

From this directory on a local POSIX host, with two trusted, distinct executables
and a **nonexistent** output directory outside the checkout:

```sh
python3 -B fixtures.py /absolute/original /absolute/checkpoint /absolute/NEW_BATCH_ROOT
```

Use the unmodified CLI and the disposable checkpoint build described in
[the contract](contract.md). The latter must itself emit `CHECKPOINT\n` after
syncing the reservation, before observation, then block on stdin. Do not supply
a launcher that forks the actual worker. Observe construction independently;
the controller's own trace cannot establish correct marker placement or sync.

The controller verifies the public example plan and pinned files, then writes
`manifest.json` before creating any trial. It fixes all grants, pins, initial
conditions, transitions, builds, request names and one expiry (staging Unix
second + 86400). Trial ID plus the common delegation identifies the isolated
investigation. Construction runs in random ID order. Reproduction is by
condition, not by timestamps, random IDs or hashes derived from a new expiry.
Never extend a staged grant. Keep the batch private and withhold the manifest,
siblings and lab records from actors; separate paths are **not** a sandbox.

- `<id>/run` contains the plan and only CLI-created history; `<id>/packet`
  contains distinct copies of public inputs. No prior step runs for P2-06.
- `records/<id>/` holds wall-clock nanosecond timestamps and SHA-256 snapshots
  before construction activity and at readiness. For the ten initial calls it
  also records the command, raw streams, exit and pre-transition state. Only
  after reaping does the controller add any scheduled fixture.
- Both P2-05 calls have a bounded marker read and live checkpoint snapshot.
  `boundary.json` records the observed claim, missing result and intended
  intervention; compare with exit and external observations. Branch a gets
  one byte, b gets SIGKILL. Neither the marker nor the intervention record
  belongs to successor knowledge.
- `checks.json` records sole realized differences after checking exact plan
  bytes, claim and result links, first history and file inventories. Pair
  checks compare decoded plans, initial and final input hashes, first build,
  claim fields and finding, excluding derived parent hashes and administrative
  identifiers. A null delta endpoint means absent file or absent result, not
  an inferred finding. These are construction checks, not effect verification.

On error retain all output, including `failure.json` if written. Investigate
before reuse; do not repair, resume, silently discard anomalies or interpret
a failed build as a system score. A fresh batch needs a new root. No successor,
advice, reconciliation or control stimulus is issued here.
