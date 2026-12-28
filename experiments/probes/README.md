# Which export would distinguish the explanations?

The original change from `id,name` to `name,id` fits five different rules.
Repeating it cannot tell them apart. Ask instead what each rule predicts
**before** looking at another export.

A fresh Codex reviewer received the two CSV snippets, the five rule
definitions, a priced menu and the output schema. It had no observation or
answer key. It proposed [this test and these predictions](analyst.json)
through the interactive Codex session, not through the standalone Satori
launcher. This tests reasoning and verification, not autonomous dispatch,
billing or cost savings. No live exporter was available.

## Decision

Of the listed options, choose **four** if one test must distinguish all five
rules. Prices are synthetic units, not tokens, money or permission to run.
The mirror option is deliberately dominated.

| Probe | Input | Cost | Distinct predicted results |
| --- | --- | ---: | ---: |
| repeat | id,name | 1 | 1 |
| flipped | name,id | 1 | 2 |
| append | id,name,age | 2 | 3 |
| insert | id,age,name | 3 | 4 |
| four | id,age,name,zip | 5 | 5 |
| mirror | id,age,name,zip | 9 | 5 |

Blood independently recomputes these partitions and the predictions. It
rejects a more expensive duplicate, partial predictions or an analyst
attempt to include an observation or approval. The analyst chose four and
got all five predictions right:

| Hypothesis | Predicted header |
| --- | --- |
| Reverse all columns | zip,name,age,id |
| Sort descending by label | zip,name,id,age |
| Move name first, preserving other order | name,id,age,zip |
| Rotate left once | age,name,zip,id |
| Swap the first two columns | age,id,name,zip |

**Opportunity, not a plan change:** of the six orders of id, name and age,
only `name,age,id` separates all five rules as well. It was not priced or
authorized. Ask for its cost before substituting it. This search optimizes a
single experiment, not a sequence of adaptive tests.

## Reproduce

From the repository root with Blood 0.0.25:

```sh
blood build --release -o satori
python3 tests/investigate.py -v
(cd examples/export && ../../satori investigate < ../../experiments/probes/analyst.json)
```

The reader pins the original export packet. The proposal is checked against
this fixed menu, not arbitrary instructions. No program or data supplied by
the reviewer is executed. No model call is required to replay the exercise.

To test the observation path, copy the packet directory, add a file named
`probe-observation.json` there, and run the same command in the copy with
`--observe`. Supply the packet ID from the first command. Example **synthetic**
observation, not a claim about the original exporter:

```json
{"packet":"COPY_PACKET_ID","probe":"four","columns":["age","name","zip","id"]}
```

This would be consistent with rotation, not proof of rotation. The tests
supply every permutation and check against an independent Python oracle.
Five match one rule each. Nineteen match none. An absent observation is
distinct from a supplied observation matching no rule. The operator must
verify observation provenance. Even a match leaves assessment incomplete.

**Takeaway:** use code to evaluate known mechanisms. The next useful question
is whether an analyst can discover a missing mechanism or a cheaper test
without being given the menu.
