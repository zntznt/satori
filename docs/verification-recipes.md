# Verification recipes · 5D.6C.1

**A preview is not a grant, test result or runnable job.** The planner
reads a current, registered contained coding draft (including a linked
revision). It identifies the two sets of bytes to compare without staging,
building, contacting a provider, changing owner history or executing the
proposal. The legacy Candidate verifier is unchanged and still rejects
these drafts.

From the Satori checkout, substitute your private workspace and review ID:

```sh
./satori work verification-plan "$store" decision-rev examples/verification/terminal.json
./satori work verification-plan "$store" decision-rev examples/verification/terminal.json --json
```

The human view summarizes the comparison. JSON includes every selected
path and both digests. The [target-only recipe](../examples/verification/target.json)
requests one structural check, regardless of language. The [terminal
recipe](../examples/verification/terminal.json) also requests a build,
terminal regressions and a check of decision effects. The last check must
distinguish local feedback from an armed revision and avoid promising an
unavailable scope comparison. A wording test cannot prove comprehension.

## Authoring the recipe

Supply an owner-reviewed, single-link regular JSON file up to 16 KiB.
Unknown fields are rejected. Version 1 uses these fields:

- `version`: `verification-recipe-v1`. `id` and capability names are
  identifiers (1–96 ASCII letters, digits, dots, underscores or hyphens,
  not starting with a dot). Treat them as labels, never commands.
- `files`: exact relative paths. `groups`: up to 16 flat selections by
  project-relative directory and literal dot suffix. No recursive scan,
  globs, hidden components, traversal, links, empty groups or overlapping
  selections. The target is added if not already selected. Up to 128
  inputs, 1 MiB each and 16 MiB total original bytes. Unlisted files
  are outside this comparison.
- `checks`: an ordered list of 1–16 distinct capability IDs. Kinds are
  `inspect`, `build`, and `test`; builds must precede tests. Both sides
  request the same checks. A capability name does not establish that a
  matching implementation exists. No paths to tools, arguments, shell
  fragments or environment overrides are interpreted.
- `requested`: `build` and `run_tests` must match the selected kinds exactly.
  Both `network` and `write_checkout` must be false. These are requests,
  not permissions received.
- `limits`: positive integers. At most 1,800 seconds per side, 65,536 MiB,
  16 CPUs and 1,048,576 output bytes per side. These are recipe format
  bounds, not allocations or overrides of host or Fleet policy.

## Reading the result

The planner validates the registered receipt and current source, then
reads the declared companion files **as they exist now**. The assignment
originally froze only the target, not these companions. For each side it
hashes the sorted sequence of relative path, space, SHA-256 and LF. Only
the target digest changes on the proposed side. The plan digest covers
the exact recipe file hash, parsed recipe, planner binary, review and
proposal identities, target-scoped revisions and both input manifests.

Use a stable owner-controlled checkout. This read is not an atomic snapshot
or a signature. A later runner must recheck the plan, resolve every
capability against trusted implementations, pin tools and isolation,
enforce limits and obtain separate execution authority. Never run a
capability by name or repurpose a preview digest as an authorization.
Until then `runner` is `unresolved`; `authorized`, `executed` and
`verified` are all false.
