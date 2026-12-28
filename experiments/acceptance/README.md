# Bloodwork · Can these results count?

**02: Can two apparently separate reports count as corroboration?** Read the [experiment and results](bloodwork-02.md). The original 152 cases remain the first inputs, followed by 24 new examples and all 512 combinations of three reports over three known origins.

A small, language-neutral comparison for Satori. This is a correctness exercise on trusted fixtures, not a security boundary or performance ranking.

## Run

From this directory, use Node.js 22 for the case runner and the toolchain for each candidate you want to try. Python and Go use their standard libraries. Rust uses serde_json with a committed lockfile. Blood needs the 0.0.25 compiler and its native toolchain.

```sh
node cases.mjs python3 assess.py
go build -o assess-go assess.go
node cases.mjs ./assess-go

cargo build --locked --manifest-path rust/Cargo.toml
node cases.mjs rust/target/debug/assess

(cd blood && blood build --dev -o ../assess-blood)
node cases.mjs ./assess-blood
```

On Windows, name the Go executable `assess-go.exe`. The harness runs the supplied executable locally; use only trusted commands. It expects the compiled program (build time is not part of the 30-second test timeout). Without arguments, `node cases.mjs` writes the synthetic input stream alone.

## Contract

Read one JSON object per line on stdin. Write one plain verdict per line on stdout, in order. All inputs are well formed. See [cases.mjs](cases.mjs) for the fixture generator. Within a case, IDs and source labels are assumed trustworthy and the packet denotes one immutable snapshot. Cases are independent.

1. An optional agreement field, `corroborate`, names one required criterion. An unknown criterion or empty required criteria → `invalid`. Otherwise a pending external effect → `reconcile`.
2. For each required criterion, use only current observations matching the objective, terms, subject and prescribed source. An irrelevant failure must not veto a matching success.
3. If any criterion has both pass and fail, return `conflict`. Otherwise any failure → `failed`. Otherwise any missing or inconclusive criterion → `incomplete`. Never average across criteria.
4. For the designated criterion only, require two passing observations with known, nonempty, disjoint `origins` arrays. Without such a pair, return `incomplete`. See [the precise assumptions](bloodwork-02.md).
5. With all criteria satisfied, the decision must match the objective, terms, subject, packet and owner. An applicable acceptance → `close`; an applicable rejection → `rejected`; otherwise → `review`.

These labels are recommendations. They do not publish, mutate a project, validate identities or authorize execution.

## Why two candidates?

There are 64 ways to distribute three independent pass flags over two candidates. Combining passes across candidates would accept 27 tables. Only 15 contain a candidate with all three passes. The other 12 are counterexamples, not an estimated error rate. Nominate each candidate in turn: 128 checks plus 24 targeted examples.

## Comparison protocol

Python, Go, Rust and Blood implement the same single-packet decision. The fixture stream fits in 1 MiB, with individual lines below 64 KiB. These limits are for the experiment; do not use these readers for arbitrary input. Do not declare a winner on these small cases. Pin toolchain versions and preserve the same fixtures, machine limits and time budget. Keep build cost, cold startup, steady-state throughput and peak memory separate. Record failures and human intervention. For an agent study, keep prompts, model settings and permitted context fixed; record actual usage rather than guessing from elapsed time.

Bloodwork 02 measures source changes and process times, not agent efficiency. The comparison cannot establish which language would be easier for a different agent or cheaper to maintain in a production service.

### Optional smoke measurement

Run `python3 sample.py python3 assess.py` or substitute a compiled executable, e.g. `python3 sample.py ./assess-go`. After one correctness check the script times seven new processes on the same 688 cases and reports median elapsed time. This includes process startup and pipe I/O, not compilation. The OS page cache may already be warm. The sample builds above prioritize quick correctness checks, not matched optimization levels.

## First correctness run

Linux x86-64, Node.js 22.14.0. Each implementation ran the same 152 cases:

| Candidate | Toolchain | Passed |
| --- | --- | ---: |
| Python | 3.15.3 | 152 |
| Go | 1.27.5 | 152 |
| Rust | 1.101.0 | 152 |
| Blood | 0.0.25 | 152 |

Blood requires a package entry point and an escaped field name (`r#requires`) for the JSON key `requires`. The tests check the actual decoded verdicts. They do not test malformed data, prove the implementations equivalent on all inputs, or establish a preferred production language.
