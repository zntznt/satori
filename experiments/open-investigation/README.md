# Blind investigation · what if the column is missing?

The reviewer saw only the original JSON record and both CSV snippets.
No mechanisms, tools, repository, response schema or suggested tests were
supplied. This was an independent Codex session, not a Satori-hosted turn.
The following is a transcription of its proposed tests; the
[predictions](predictions.json) use ordered pairs because the input order
must be observed, not assumed to survive JSON parsing.

## What the example establishes

Both CSVs map id to 1 and name to Alpha. This one record preserves the
mapping but changes positions. That is not proof that every record is intact,
that positional consumers are safe, or that the change was intentional.

The reviewer suggested reversing fields, sorting descending, using a fixed
schema, or reordering upstream. The last two challenge the earlier
[permutation-only experiment](../probes/README.md). A schema can discard data;
an identical file can result from a different component.

## Predictions before testing

If a third field is accepted, try the same record in two orders. Capture the
ordered keys **immediately before serialization** in both versions. Assuming
the supplied order reaches that boundary:

| Candidate behavior | A: id,name,code | B: name,code,id |
| --- | --- | --- |
| Reverse order | code,name,id | id,code,name |
| Descending name sort | name,id,code | name,id,code |
| Fixed two-field schema | name,id | name,id |

A alone separates the three listed behaviors. B checks whether output
changes when only input order changes. Neither was established as cheapest:
no exporter, execution prices or permission to run a real probe were supplied.

## What was checked independently

Run `python3 tests/open_investigation.py -v` from the repository root.
The test uses synthetic serializers, not a production implementation.

- All six predicted headers **and values** match the simulated mechanisms.
  The fixed two-field schema drops code in both trials.
- A fixed three-field schema can reproduce both descending-sort predictions.
  A new field such as zip separates these two particular implementations if
  accepted. It does not establish how an unknown exporter handles new fields.
- Reversing upstream and serializing as received produces identical bytes to
  reversing inside the serializer. Inspecting only CSV output cannot locate
  the change. The boundary trace matters.

**Owner decision:** Can both real versions accept a disposable third field,
and can we observe their inputs at the serialization boundary? If not,
inspect the schema and field mapping before scheduling additional exports.
Check positional consumers separately; do not change the baseline yet.
