# Assess one decision packet

Run `satori assess` inside a packet directory. Add `--json` for the same
assessment with the current snapshot and structured findings. Exit 0 means
**an assessment was produced**, not that the work passed. Invalid or unreadable
input returns 2 and, in JSON mode, an error object on stdout.

Start with [the export example](../examples/export/packet.json). It records a
schema pass and a comparison pass, but the latter refers to older bytes. The
reader reports the missing comparison. It does not run a replacement check.

## Prepare a packet

Use a stable, operator-controlled local directory. For the first pass, supply
`packet.json` with `evidence: []` inside `packet` and `decision: null` alongside
it. Use the example's exact field names. Unknown fields are errors.

- Set `version` to the string `"1"`. The agreement names the objective, terms
  revision, owner, request and 1–32 criteria. Each criterion identifies its
  expected source and whether it requires independent support.
- The manifest names three distinct regular files: baseline, candidate and
  fixture. IDs and filenames use 1–96 ASCII letters, digits, underscores,
  hyphens or dots; no leading dot. No directories, symlinks or references to
  packet.json. Limits: 256 KiB for the JSON, 8 MiB per input.
- Set `pending` if an external effect has not been reconciled. That blocks
  closure even when all checks pass.
- Capture `snapshot` from the JSON output **when collecting evidence**. Preserve
  it with the observation. Never refresh a historical observation's snapshot
  just because the files changed.
- Supply up to 128 uniquely identified observations. Record the criterion,
  source, pass/fail verdict, current flag, original snapshot and up to 16
  origin IDs. These are claims by the producer. Two reports with overlapping
  origins cannot by themselves establish independent support; two nonempty,
  disjoint sets are needed. Missing origins cannot establish independence.

## Interpret the handoff

Read `findings` for counted observation IDs and `excluded` for rejected claims.
The aggregate priority is reconcile, conflict, failed, incomplete, then review.
Review needs the designated owner. A matching decision changes review to
`close` or `rejected`. To inspect an existing decision, supply an object like
`{"actor":"maintainer","packet":"<64 lowercase hex digits>","choice":"accept"}`
instead of null. Use the packet ID returned at review; the other choice is
`reject`. Plain assess neither creates nor persists decisions. Use [store mode](decide.md) for local owner decisions; it refuses embedded votes.

The snapshot contains SHA-256 digests of the three files' raw bytes and of the
typed agreement encoded by Blood's std.json.encode. The packet ID hashes the
typed packet encoding, one LF byte, then the typed snapshot encoding. The
decision itself is outside that binding. JSON formatting is insignificant;
array order matters. Treat this as a pilot encoding, not a cross-version wire
standard.

**Trust boundary:** hashes identify reviewed content. They cannot prove who
submitted a report, whether a check ran or who approved it. Source labels,
origin IDs, freshness and actor identity are supplied, not authenticated.
Files are read sequentially, not as an atomic filesystem snapshot. Use a
quiescent copy. No status grants permission to execute, retry or publish.
