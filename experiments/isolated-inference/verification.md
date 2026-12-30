# Verification plan

**Scope:** Linux, one machine, local directory locks, temporary synthetic assignments. No account, reader records or real inference. The independent checker creates disposable directories and speaks the [wire contract](contract.md) to a child process. It is not imported by Blood. An observed send is a turn frame, not a live transaction.

## What would count against the design?

| Hypothesis | Evidence sought | Counterexample |
| --- | --- | --- |
| H1: prevent unauthorized sends | Count starts and turns separately, inspect durable reservation at turn, race writers. | Sending even once after refusal or twice for a slot. |
| H2: preserve uncertainty | Stop mid-exchange, inspect disk, restart against the same slot. | Success inferred from exit alone, fabricated usage, or a retry. |
| H3: reconstruct work without a session | Four separate completed processes, then fresh follow-ups. | Any dependency on a surviving process, incomplete barrier, or wrong answer pairing. |
| H4: distinguish execution from truth | Complete a deliberately wrong answer. | Treating transport completion as semantic approval or suppressing plausible but incorrect text. |
| H5: restrict supplied context | Inspect exact decoded turn inputs and test deliberate substitutions. | Giving a follow-up another reader's records, sibling answers or unapproved text. |

## Scenario index

| Admission | Execution | Continuity |
| --- | --- | --- |
| A01 valid | B01 unexpected early event | C01 foreign marker |
| A02 modified request | B02 wrong identity | C02 wrong reader |
| A03 expired | B03 model switch | C03 swapped answer |
| A04 isolation absent | B04 partial as final | C04 modified answer |
| A05 excess tools | B05 duplicate final | C05 early follow-up |
| A06 unavailable quota | B06 oversized | C06 readers sharing labels |
| A07 paid route | B07 absent usage | C07 duplicate submission |
| A08 failed persistence | B08 malformed metered exchange | C08 interrupted sequence |
| A09 race | B09 interruption | C09 missing approved context |
| A10 replay | B10 tool request | C10 clean lifecycle |

| Combined | What must remain distinct |
| --- | --- |
| D01 expiry after reservation | Grant lifetime vs already consumed slot |
| D02 plausible answer, substituted model | Plausibility vs eligibility |
| D03 prohibited event after answer | Text vs conformance before done |
| D04 crash after dispatch | Unknown result vs proven nonexecution |
| D05 new process reuses uncertain slot | Recovery vs duplication |
| D06 plausible usage on wrong turn | Number vs attribution |
| D07 authentic record on wrong assignment | Integrity vs applicability |
| D08 successful, wrong answer | Execution vs correctness |

## How to interpret a run

Keep test failures visible. Classify each as controller, fixture, ambiguity, missing requirement, environmental limit or architecture gap. Ordinary scheduling cannot reliably target every crash window. A successful forced termination is not a power-loss test. A protocol failure can occur before the peer's usage frame is observed. A missing measurement remains unknown.

Never infer host isolation, provider behavior, accounting settlement or superiority over a checklist from this suite. See [trust boundaries](threat-model.md).
