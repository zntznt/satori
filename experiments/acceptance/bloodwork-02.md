# Bloodwork 02 · The cost of changing a rule

**Question:** What changes when an agreement requires two reports with independent evidence origins for one criterion? All four candidates passed all 688 cases. Blood had the lowest median process time on these fixtures. Python required the fewest lines of new evaluator code. Neither result selects a production language.

## A counterexample

Two reports cite different articles. Both articles rely on the same patent. A third report records a physical measurement made independently of that patent. With only the first two, corroboration is missing. With the third, a qualifying pair exists.

A report based on both patent and measurement is still one report. Given reports with origins {A,B}, {A}, {B}, the last two qualify even though neither is independent of the first. A greedy algorithm that permanently selects the first report gets this wrong.

## Scope and assumptions

An agreement may set `"corroborate": "comparison"`. That criterion must exist in `requires`. Omitted or null means the original rule. All original eligibility checks still apply. In particular, `source` is an eligible role, not a provenance identifier.

For this criterion, find **any two** applicable passes whose sets of underlying origin IDs are nonempty and disjoint. The optional `origins` field contains canonical, case-sensitive strings. Omitted, null or empty arrays and arrays containing an empty string cannot establish independence. Duplicate IDs confer no extra support. A pass with unknown lineage does not invalidate an otherwise qualifying pair. No favorable pair cancels applicable failures, conflicts or inconclusive observations. Acceptance still needs the current authorized decision.

These are trusted fixtures. Each case is a separate world; labels are local to it. The experiment assumes complete declared roots, not citation URLs. It cannot detect omitted dependencies, aliases, correlated measurement errors, fabricated identities or reviewers influencing one another. Disjoint declared roots are a conservative policy for a particular claim, **not** a statistical independence test. The pair search is quadratic in report count in the worst case, before accounting for root comparisons. Do not infer large-graph scaling.

## Correctness and change cost

- Existing prefix: 152 byte-identical cases compared to [Bloodwork 01](https://github.com/zntznt/satori/tree/2aa96c2/experiments/acceptance).
- 24 named examples include stale reports, overlapping roots, a later qualifying pair, unknown ancestry and decision precedence.
- 512 tables: each of three reports draws any subset of three roots. The empty subset cannot corroborate. Expected outcomes use three bitwise comparisons rather than the evaluators' string-set implementations.

Without the requirement, every table closes. Counting two or more distinct roots in the union would accept 490. Requiring a disjoint pair accepts 204 and returns incomplete for 308. These are exhaustive counts in this small world, not rates of real review failures.

| Candidate | Evaluator diff (+/−) | Cases passed | Main change |
| --- | ---: | ---: | --- |
| Python | 13/1 | 688 | Sets and pair combinations |
| Go | 40/1 | 688 | Optional key and explicit pair scan with a lookup map |
| Rust | 22/3 | 688 | Borrowed JSON arrays and overlap checks |
| Blood | 30/0 | 688 | Optional typed fields, support vectors and pair checks |

Counts are from git diff --numstat against 2aa96c2, excluding the common harness and docs. The unmodified Python candidate failed the first new test as expected. All four first revised candidates passed the shared runner without a corrective code edit. Blood decoded the older records with its new optional fields. No new dependencies were needed. One assistant implemented these sequentially with shared context. This is not a blind comparison of implementation time, token cost or independent agent skill.

## Timing observations

Linux x86-64; one CPU quota, 640 MiB memory limit, no swap for the measurement scope. Python 3.15.3, Go 1.27.5 (GOMAXPROCS=1), Rust 1.101.0 with Cargo release profile, Blood 0.0.25 --release. Node.js 22.14.0 generates fixtures outside the timed region.

| Median ms per fresh process | 01 on 152 | 02 on same 152 | 02 on 512, rule off | 02 on 512, rule on |
| --- | ---: | ---: | ---: | ---: |
| Python | 32.92 | 37.08 | 44.67 | 43.06 |
| Go | 4.20 | 4.23 | 15.52 | 13.90 |
| Rust | 2.66 | 2.98 | 11.09 | 9.13 |
| Blood | 1.45 | 1.39 | 3.29 | 3.52 |

Nine rounds, rotating the four conditions within each language, after one untimed run per condition. The left pair compares revisions; the right pair compares the updated evaluator with or without the policy key on the same reports. Process startup, input transfer, JSON and output are included. Build time, model use and peak memory are not measured. The host was shared. The right pair differs in payload, verdict length and code paths; lower times with the rule enabled do not prove that adding work speeds up evaluation. These timings are descriptive, not a reliable estimate of the incremental cost of one check.

## Reproduce

From the repository root in a checkout containing Bloodwork 02, create an isolated baseline and build both versions. Use the toolchain versions above, plus a compatible Clang for Blood. The first Cargo build may fetch dependencies.

```sh
set -eu
old=$(mktemp -d)
git archive 2aa96c2 experiments/acceptance | tar -xf - -C "$old"
old="$old/experiments/acceptance"
export GOMAXPROCS=1 CARGO_BUILD_JOBS=1
for dir in "$old" experiments/acceptance; do
  (
    cd "$dir"
    go build -p=1 -o assess-go assess.go
    cargo build --release --locked --manifest-path rust/Cargo.toml
    (cd blood && blood build --release -o ../assess-blood-release)
    node cases.mjs python3 assess.py
    node cases.mjs ./assess-go
    node cases.mjs rust/target/release/assess
    node cases.mjs ./assess-blood-release
  )
done
python3 experiments/acceptance/compare.py "$old" --release
```

The comparison assumes trusted local builds and does not impose host resource limits. The next useful experiment is not another speed contest: give the owner a concrete witness pair, or explain which shared origin prevents acceptance. Keep the production language decision open until a real handoff tests integration and recovery.
