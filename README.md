# Satori

**Keep projects moving while you're away, without losing control of what gets done.**

Satori is a local-first framework in development for coordinating AI-assisted work across people, tools and machines. The first milestone is a trustworthy handoff: a short account of what changed, what the evidence establishes and which decision still needs you.

> **Status: Blood CLI for local assessments, decisions and recovery.** There is no installed service or autonomous scheduler yet. Offline examples use synthetic data. The optional supervised pilot requires authenticated access.

## What should happen overnight?

You ask for the cause of an export regression. You authorize two attempts, allow a local patch and prohibit publication. A worker restarts. A test passes, but on yesterday's revision. The missing fixture arrives after the second attempt.

Satori should return something like this:

> **Cause still unknown.** The schema check passed. The comparison covered the wrong revision, and both attempts are spent. The fixture is now available. Nothing was published. Authorize one more comparison?

A new session doesn't renew a budget. A passing test on another revision doesn't establish success. Accepting the explanation doesn't authorize a release.

## Try the read-only handoff

Build with Blood 0.0.25 (tested on Linux). No Python runtime is needed.

```sh
blood build --release -o satori
cd examples/export
../../satori assess
../../satori assess --json
```

The example reports a passing schema check and a missing comparison. The
comparison did pass, but on the wrong revision. [Packet format and trust
boundaries](docs/assess.md) · [Blood source](src/satori.blood)

To run the optional black-box tests after building, use
`python3 tests/assess.py -v` from the repository root.

## Record an owner decision

With a separate private store, `satori decide` records acceptance or rejection
of a reviewed packet with a reason. It checks the files again and refuses
stale submissions. [Set up the local store and review a packet](docs/decide.md).
The example above is deliberately not ready for approval.

## Resume a bounded investigation

The [two-attempt walkthrough](docs/recovery.md) runs a deterministic worker
across fresh processes. A missing fixture blocks comparison. An authorized
header check can use the final attempt, but a late fixture cannot grant a third.

## Inspect the inference boundary

[Preview a bounded brief and verify a proposed explanation](docs/inference.md).
The offline checks do not start inference. A separate [supervised Codex pilot](docs/supervisor.md)
can consume subscription usage and requires explicit operator checks.

[Local CPU trial](experiments/local-trial/README.md): a model reversed the column move. The verifier rejected it. Keep this comparison deterministic.

[Choosing the next export test](experiments/probes/README.md): a blinded Codex proposal, five competing explanations and a smaller unpriced alternative verified in Blood.

[Open investigation](experiments/open-investigation/README.md): a reviewer without a hypothesis menu identified possible field loss and an upstream explanation. Use the [handoff](docs/recovery.md#read-the-handoff-after-a-restart) to separate observations from permission to proceed.

## Run the experiments

From the repository root, with Node.js 22 and Python 3:

```sh
node experiments/lifecycle.mjs
node experiments/acceptance/cases.mjs python3 experiments/acceptance/assess.py
```

The first checks 1,024 combinations of decision inputs and 12 examples. The second checks 688 cases, including every way three checks could pass across two candidates and whether two reports depend on the same underlying source. The [Go, Rust and Blood candidates](experiments/acceptance/README.md) use the same cases.

[Bloodwork 02: results and reproduction steps](experiments/acceptance/bloodwork-02.md) · All four implementations passed. The study compares edit size and process timings, not production readiness.

[Bloodwork 03: recovering the last attempt](experiments/recovery/README.md) · A mixed-language race exposed a double grant. The corrected candidates passed 38 races and 36 forced terminations.

## Explore the design

- [Charter](docs/charter.md) — what Satori is for, and what it should leave to people.
- [Objective lifecycle](docs/lifecycle.md) — why an objective, an authorization and an attempt have different lifetimes.
- [Pilot roadmap](docs/roadmap.md) — what to build and what would count as progress.

[MIT licensed](LICENSE).
