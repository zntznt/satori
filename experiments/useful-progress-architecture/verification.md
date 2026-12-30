# Verification matrix · proposed, not executed

Use fresh disposable grants on stable local files. Preserve all existing pilot tests, including [tests/recovery.py](../../tests/recovery.py) lines 15–82 and 113–209. Record before/after file inventories, original grant, response shape, request identity, linked claims and results, and recomputed balance. Check semantic differences, not simply different IDs or zero exits. A and B are independent proposals.

| Gate | Contrast | Required observation |
|---|---|---|
| A1 | First linked miss, still absent, one unit; separate allowed/denied grants | Conditional first-line option with cost vs explicit denial. Same null assessment, original history and balances. Repeating handoff produces no net file change. Eligible fresh request selects headers vs blocks without claim. |
| A2 | Before any claim; absence with permission enabled | No immediate header option. First eligible step records charged primary miss; one-unit grant exhausted, two-unit grant has one left. |
| A3 | Usable first lines vs blank/non-UTF-8 with valid pins | Never promise value. Charged header finding vs header unavailable. Neither resolves the full comparison. |
| A4 | Restore after advice; remaining vs exhausted | Eligible fresh step takes primary, not headers; no new claim when spent. No third attempt or automatic acceptance. |
| A5 | Pending effect or conflict in a valid initial packet; packet changed after first claim | No unconditional advice to act. Initial hold distinct from later binding error. No new claim. Never mutate an existing plan to create the contrast. |
| A6 | Pause, expiry, terminal finding, unresolved claim, corrupt history, replay | Distinct stop/hold, reconciliation or error as applicable. No new charge. Unresolved claim takes precedence even over replay. |
| A7 | Matching fixture and exhausted balance | Preserve verified assessment, excluded wrong revision and new-authority advice. No owner-store read. Review schema and string consumers. |
| B1 | Wrong returned fixture, with and without handoff | Existing baseline can charge. With B, hold before claim, one remaining, unchanged history. No fallback. Repair permits a fresh primary. |
| B2 | Unreadable return vs confirmed mismatch vs absence | I/O error vs hold vs permission branch. No free comparison, no treating unknown as absent. Initial missing or initially changed fixture still charged under narrow B. |
| B3 | Wrong returned fixture plus unreadable candidate | Fixture rejection precedes export read; no claim. With valid returned fixture, a post-claim read failure instead leaves unresolved expenditure. |
| B4 | Preclaim rejection, fixture then disappears; same request ID | No durable rejection. With permission and valid exports, resubmission can spend on headers. A committed ID cannot spend twice. |
| B5 | Fixture changes or vanishes only after a synced primary claim, exports match | Charged input changed or missing result; no fallback switch or refund. Use a separate instrumented fixture with an independent ordering witness. Endpoints alone cannot prove timing. |
| B6 | Pause/expiry observed just before publication vs after commitment | No new claim before. After commitment retain the unit as spent, stop per existing guards. Do not claim continuous enforcement. |
| B7 | Two concurrent final requests; link succeeds but cleanup fails; unresolved observation | At most one final claim. Restore under lock, count surviving valid claim, reconcile unresolved work before replay. No inference from process exit alone. |
| B8 | Candidate changed on fallback, confirmed absence | Keep current charged input-changed behavior. Do not silently broaden B to export checks. |

A can proceed to review with the current execution behavior. B requires explicit owner acceptance of scope, repeated reads, rejection semantics and fault precedence. Missing evidence for timing must be marked unresolved, not converted to a pass. No archived trial replay.
