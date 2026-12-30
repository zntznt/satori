# Explain a revision · M0.2 v1

Eight synthetic before/after cases for an offline reader comparison. This directory is the **steward copy**, not a participant package. No reader trial or Satori execution is part of the freeze. These records are not CLI packets. See the [design contract](protocol.md), [scoring rubric](scoring.md) and [research programme](../../docs/research.md).

## Verify the design

From this directory, Python 3.10+ standard library:

```sh
python3 -B validation/check.py
```

The [manifest](manifest.json) pins the 18 author files by SHA-256. It detects drift, not authorship or semantic correctness. Preserve the original manifest separately before a study. If policy, fixtures or scoring change, stop and review a new version rather than silently refreshing hashes.

## Steward procedure for a separately approved reader study

1. Keep this tree private during use. Authors, prior readers and anyone able to retrieve the design, keys, unassigned records or assigned records ahead of schedule are ineligible. Do not publish the key or use a session with repository access. If exposed, reserve these cases for training and construct unseen variants.
2. Use the blocks and randomization in the protocol. Keep mappings, timings and scoring copies outside this tree in restricted storage. The CSVs under evaluator are empty templates.
3. In a trusted, stable checkout, run `python3 -B validation/check.py --export 01 B /private/staging` with the assigned two-digit case, B or C and an existing private parent outside the checkout. Deliver only the resulting random directory in an isolated workspace. Never share the command, parent, manifest, repository history or evaluator materials. File selection is an allowlist, not an access-control mechanism.
4. Lock all initial handoffs before distributing [the questions](follow-up.md) alone. No answer feedback. Blind and score as specified. Report uncertainty and limitations; paper judgments are not evidence of operational safety.

**Next decision:** review the frozen design before authorizing M0.3. The nine-case, four-arm software screen is not this study.
