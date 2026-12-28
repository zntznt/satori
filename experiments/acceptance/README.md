# Bloodwork 01 · Can these results count?

A small, language-neutral comparison for Satori. This is a correctness exercise on trusted fixtures, not a security boundary or performance ranking.

## Run

From this directory, use Node.js 22 and Python 3 or Go. No third-party packages.

```sh
node cases.mjs python3 assess.py
go build -o assess-go assess.go
node cases.mjs ./assess-go
```

On Windows, name the Go executable `assess-go.exe`. The harness runs the supplied executable locally; use only trusted commands. It expects the compiled program (build time is not part of the 30-second test timeout). Without arguments, `node cases.mjs` writes the synthetic input stream alone.

## Contract

Read one JSON object per line on stdin. Write one plain verdict per line on stdout, in order. All inputs are well formed. See [cases.mjs](cases.mjs) for the fixture generator. Within a case, IDs and source labels are assumed trustworthy and the packet denotes one immutable snapshot. Cases are independent.

1. Empty required criteria → `invalid`. Otherwise a pending external effect → `reconcile`.
2. For each required criterion, use only current observations matching the objective, terms, subject and prescribed source. An irrelevant failure must not veto a matching success.
3. If any criterion has both pass and fail, return `conflict`. Otherwise any failure → `failed`. Otherwise any missing or inconclusive criterion → `incomplete`. Never average across criteria.
4. With all criteria satisfied, the decision must match the objective, terms, subject, packet and owner. An applicable acceptance → `close`; an applicable rejection → `rejected`; otherwise → `review`.

These labels are recommendations. They do not publish, mutate a project, validate identities or authorize execution.

## Why two candidates?

There are 64 ways to distribute three independent pass flags over two candidates. Combining passes across candidates would accept 27 tables. Only 15 contain a candidate with all three passes. The other 12 are counterexamples, not an estimated error rate. Nominate each candidate in turn: 128 checks plus 24 targeted examples.

## Comparison protocol

Python and Go are initial baselines. Rust and Blood remain candidates. Do not declare a winner on these small cases. Pin toolchain versions and preserve the same fixtures, machine limits and time budget. Keep build cost, cold startup, steady-state throughput and peak memory separate. Record failures and human intervention. For an agent study, keep prompts, model settings and permitted context fixed; record actual usage rather than guessing from elapsed time.

Then measure a change: require two independent evidence origins for one criterion. Assess the edits, correction attempts, new tests and regressions. A language that runs the original exercise quickly but makes this change unreliable may be a poor fit. No performance or agent-efficiency claims have been established.
