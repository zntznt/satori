# I11-H · What can be inferred from one synthetic attempt?

Scope: frozen offline v1 plus publication amendment, trusted stable local inputs and directory. I read both before writing the decision model in `oracle.py`, without prior results or implementation. I then inspected the source and wrote `probe.py`; this uses only contract example replies, generated evidence and isolated temporary directories. No dependency on the existing checker, no attempt to measure host controls. Filename:line below refers to `base/blood/src`.

## Independent transition and vocabulary table

| Condition (in order) | Finding / transition | Knowledge, permission and action |
|---|---|---|
| Invalid candidate, grant or pre; cancellation before reservation; replay | Refuse, no new assessment | No new start. Existing record, if any, separate. |
| Valid inputs and eligible permit, unused slot | Reserve once | Consumes attempt; does not establish a send. |
| Valid stage has expired (now ≥ until) | stale on *all* its keys | Even a prior false no longer counts as fresh contradiction. |
| Fresh designated votes ∅ / {true} / {false} / both | unknown / satisfied / contradicted / conflict | Set, not tally. Filter source after syntax and stage validation. |
| Any pre key not satisfied | Negative assessment, other three unknown | started=false; post not reviewed. |
| All nine satisfied, still eligible | Emit initialize; observe | started=true for completed exchange, no model authority. |
| Broken exchange, invalid/missing post after send, lost permission before commit check | Incomplete, hold or inspection refusal | Not a finding or rejection. No retry or inference of nonexecution. |
| Complete wire | satisfied / unknown (missing isolation only) / contradicted (any explicit mismatch) | Contradiction dominates missing ack; typed mismatches distinct from invalid framing. |
| Successful collection | Refresh stage ages. Any contradicted → rejected; else all 12 satisfied → qualified; else inconclusive | Successful command can record negative. No assessment grants action. |
| Verified committed chain | Historical assessment + current/stale + authority none | Reviewed byte drift, cancellation or elapsed evidence prevents current. Permit expiration alone does not. Acknowledgment not required. |

Unknown can mean unobserved, ignored-only, or absent ack. Conflict is dual admissible testimony, not a veto. Stale on a finding describes collection-time evidence; stale on a record concerns applicability at inspection. Hold describes incomplete verification, not a fourth completed assessment. Inspection refusal alone does not diagnose cause. Current is not a success grade. The profile needs no optional/exempt state.

## Findings

**I11-H-F01 · H01–04 — bounded conformance, informational.** Expected unanimous necessity and sufficiency, no voting, no cross-source veto, no assessment from malformed evidence. See profile.blood:41–102 and controller.blood:16–46. Probe: normal; per key missing, negative, mixed, wrong, ignored; files/clean additionally 32 vs 33 facts, cross-stage, bad types/tokens, duplicate object fields including escaped equivalent, wrong identity, reversed conflict, missing plus negative, true from wrong source vs valid false. Compare all twelve states, not only grade. Malformed pre avoids reservation; malformed post leaves it spent. This supports a Boolean assertion model, not sufficiency for isolation. Disposition: bounded to this profile; source text is a routing label, not independent provenance.

**I11-H-F02 · H05 — timing limitation, moderate interpretation risk.** Evidence should reflect publication freshness. controller.blood:27–28,42–58 samples findings before serialization and report publication; even for pre-only negatives no further evidence refresh occurs. Only cancellation and permit are checked again. ledger.blood:33–43 includes file and directory sync between sample and commit. A delay spanning evidence expiry can yield historical qualified with immediate stale applicability instead of a commit-time inconclusive. No atomic guarantee follows from the amendment. Not a demonstrated false current: ledger.blood:64–67 checks the minimum deadline on inspection. Disposition: do not infer evidence was fresh at commit link from the grade alone. This gap is source-derived; aged-pre tests expiry *before* the final sample, not while syncing.

**I11-H-F03 · H06–07 — revision semantics, informational.** Expected exact binding and history rather than freshness by label, semantic equivalence, or continuing entitlement. See ledger.blood:52–78. Probe history: label, byte-only change and restoration of each reviewed candidate/pre/post, elapsed permit then elapsed post, compare immutable record bytes. Normal tests cancellation; files-missing changes unused post. A restored byte match can become current again; identity is an endpoint comparison, not proof of uninterrupted continuity. Disposition: appropriate only under trusted stewardship; no rollback resistance claimed.

**I11-H-F04 · H08 — lossy diagnosis, moderate limitation outside lab.** Probe protocol-contradicted (model), protocol-isolation (false ack), protocol-mixed (wrong model and absent ack). Expected same grade and protocol finding; distinct causes are unavailable to inspect/explain. adapter.blood:wire_result returns a single string; controller.blood:43–54 and ledger.blood:9–12 retain neither a property vector nor a transcript digest. No later question about which property failed or whether another was missing can reliably be answered from this record. Disposition: intentional contract fit for the fixed decision; not evidence for per-property attribution. No claim about external logs.

**I11-H-F05 · H09–10 — bounded separation, informational.** Expected started=false on nonpass pre; true even on completed negative wire; none on every readable assessment. Probe compares observed stdout presence to predicted admission, reserved and commit existence, run status and inspect fields. controller.blood:31–58, ledger.blood:60–78 separate these dimensions. A hold can follow actual output; it cannot attest no action. No process, account, inference, or economic permission follows. Disposition: use only the vocabulary above. This test does not independently validate outbound frame order, durability under power loss, or adversarial record rewriting.

## Observed comparison and reproduction

From the directory containing this report, with the frozen qualification tree as base/ and a trusted matching release binary:

```
~/.local/bin/heavy python3 -B probe.py /absolute/path/to/qualify
```

One serial guarded Linux run (binary SHA-256 68fc239a4dbde2b2e75632b414f2cf263b9797d6cbe367c63a8c678547796335): **95/95 matched** (15 qualified, 19 rejected, 39 inconclusive, 22 refusal/hold). See observations.txt by case name. No mismatches on assessed cases. H01–04 actual grades and states matched including reversed duplicates and malformed pre/post distinctions. H05 expiry-at-input yielded stale; aging during wire produced started=true, inconclusive/stale. The expiry input uses integer now at fixture construction, so equality vs later is established by source, not clock instrumentation. H06–07 label unchanged in effect, byte drift stale, restoration current, permit expiry current, post expiry stale, record bytes unchanged. H08 three causes yielded indistinguishable findings. H09–10 no observed authority other than none; protocol-invalid emitted output but did not commit. Tests compare inspect, not human explanation rendering. Boundary sleeps presume modest local scheduling delay; wall-clock jumps, malicious stewards and simultaneous changes are not covered.
