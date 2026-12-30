# I11-O · Independent offline acceptance

**Advance to the next offline study, conditional on the integrated family and timing gates passing.** No redesign indicated; authority remains none.

Oracle: v1 contract and amendment plus v2 delta. A decoded alias is the same key; explicit null isolation or any duplicate must hold. A valid different model is a typed contradiction, including escaped controls or Unicode. Count bytes through LF, not characters. Prequeued output is premature even if only a prefix is available.

Ran the independent probe in two disjoint batches under the native heavy lock (combined here for reproduction: from the v2 root run `~/.local/bin/heavy python3 -B validation/acceptance.py /absolute/path/to/qualify` without optimization; integration adapted paths and made mismatches fatal). Transcript bytes taken directly from v1 contract examples, separate fixture builder, response before event, inputs preloaded; this part tests content, not order. All 15 new attempts matched:

- Qualified: escaped identity and result keys including tier and isolation.
- Rejected: escaped NUL suffix, surrogate pair, raw supplementary character with tabs to exactly 16,384 bytes.
- Held: same at 16,385; malformed UTF-8; raw NUL and tab in string; escaped null isolation and duplicate null in either order; unsigned overflow, leading zero, exponent and leading plus IDs.
- Exact three outbound frames and silent nonzero replay throughout. Verified committed report digest and current/none inspection, or spent reservation without commit and no usable inspection.

Checker challenge (separate): queued initialize plus one opening brace in a pipe, kept writer open. Peer.expect followed by silent detected all three initial read caps: 134 and 136 buffered, 135 independently queued. No identity released. This is not proof against sends racing after the silence window.

Source review: adapter checks the same minimum deadline separately before all three writes, including between initialized and thread/start. Controller resamples both stages after post validation and checks a positive against evidence and permit after report publication. Inspection binds permit bytes, not continuing permit validity. These are sampled gates, not atomic publication or continuous cancellation. I did not repeat the integrated timing, recovery or baseline suites.

Residual checker limitations: check_time bounds most cutoffs by run start and verification, not exact acquisition phase; expired_exchange adds a stronger lower bound. Publication matrix pins the current implementation's observed files and exit codes, so a permitted earlier positive veto could require updating that oracle. Neither issue demonstrates a candidate bypass. No conclusions about live evidence, cleanup, account rights or authority.
