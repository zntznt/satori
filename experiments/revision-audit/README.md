# M0.3 · Preflight and capability audit

**Partial, 2026-12-28.** Study A held before assignment. Study B inspected the local CLI; no changes to the runtime. Study C deferred. Not a performance comparison. Keep outside participant workspaces.

## Isolation gate

The [frozen study](../revision/README.md) verified eight histories and 18 files; manifest SHA-256: 1b1c3e596ec6213c1fa84d506f3311234354d03b3e05e828a1fb569500f7a788.

One fresh, non-inheriting session received only a dummy user task about crates. It returned the correct count (6) and marker ORCHID-41. It reported no preceding conversation or retrieved memories, but workspace context, persistent-memory instructions and access to filesystem, memory and peers. No tool use was observed. That is not enforced isolation. No actual retrieval of the key was demonstrated or attempted.

**Disposition:** exclude this session and all technical auditors. No reader cases delivered, no arm assignments, responses, judges or timing results. Do not count this as an error by a participant.

Before an approved retry, use a reader environment with only supplied text, no project or history injection, no memory, file, network, tool or peer capabilities, and no cross-reader persistence. Verify configuration and emitted events independently, not just by asking the reader. Test dummy-only sequential delivery, immutable handoff capture before questions, reloading only the matching materials for follow-up, deadlines, and missing telemetry. Never substitute a new payload into the single-turn export supervisor. If the environment cannot meet these conditions, retain the hold or separately review a different protocol.

## Capability matrix

Two independent source audits, plus targeted checks against the existing CLI. The study histories are not CLI packets. An operator must supply files, assertions and snapshots. A review-ready result is neither owner acceptance nor proof of causation.

| Cases | Capability and limit | Basis |
| --- | --- | --- |
| 01, 06 | **Native:** current comparison support and bounded reservations on P. **Manual:** attribute external work to L rather than G. Changed raw packet bytes hold the original run; no combined successor assessment. | [Handoff](../../src/handoff.blood), [recovery](../../src/recovery.blood) |
| 02, 03 | **Unsupported:** reconcile omitted contrary evidence against an archive. The same current index cannot distinguish omission from a documented fixture mismatch. **Manual:** inspect the execution trace and retain a reason. | [Evidence and assessment](../../src/satori.blood), probes below |
| 04, 05 | **Native:** exclude a noncurrent report and count surviving applicable support. **Composable:** compare retained packet assessments, original receipt and run status. **Manual:** establish legitimacy of withdrawal and independent collection. | [Assessment](../../docs/assess.md), [owner decisions](../../docs/decide.md) |
| 07 | **Native:** changed candidate bytes make prior snapshots inapplicable. An external ID by itself does not establish a byte change. | Modified-input and stale-decision checks |
| 08 | **Unrepresented:** a display-only name outside the reviewed data has no effect by construction. No alias history. This is not equivalent to reformatting a pinned packet. | [Local boundaries](../../docs/lifecycle.md) |

Locating the causal mechanism, making a release decision and judging whether to interrupt the owner are outside these checks. No conclusion about attention savings or checklist effectiveness follows.

## Reproduction and observations

Fleet job fleet-3f0e0166d02549f5, Codeboy Linux x86_64, exit 0. Runtime revision 55d1cc8; tracked snapshot dc937dae2c28e23acbe2a66aa9bae02b434e719998578f85573d7102e54d7d8b. The untracked study materials were not in the worker snapshot. Nine targeted black-box tests passed (3 assessment, 2 decision, 4 recovery). Five additional assertions used disposable copies of the bundled export example, not participant data.

| Change | Actual assessment |
| --- | --- |
| Add applicable failing comparison alongside a passing one | conflict |
| Remove failing report entirely | review, no exclusion |
| Retain it marked noncurrent | review, stale observation listed |
| Remove it and mark sole supporting comparison noncurrent | incomplete |
| Add another applicable pass | review |

The noncurrent flag is a supplied assertion, **not** a verified Q9 trace or a withdrawal reason. The extra pass is a synthetic input, not proof of independent collection. The first gap to investigate is whether a reviewer can account for disappearing evidence from two preserved reports and the archive. Do not infer that a new runtime feature is necessary yet.

Run from a disposable checkout under normal resource controls:

```sh
set -eu
uname -sm
export RAYON_NUM_THREADS=1
"$HOME/.local/bin/blood" build --release -o satori
python3 tests/assess.py -v Assess.test_example_and_read_only Assess.test_independence Assess.test_modified_inputs
python3 tests/decide.py -v -k test_stale_before_and_after -k test_restart_and_replay
python3 tests/recovery.py -v -k test_joined_handoff -k test_handoff_holds -k test_handoff_reconciles -k test_packet_drift
python3 -B - <<'PY'
import sys
sys.path.insert(0,"tests")
from assess import Assess
t=Assess()
t.setUp()
try:
 t.diff["snapshot"]=t.schema["snapshot"]
 t.reports.append(dict(t.diff,id="contrary",verdict="fail"))
 def check(label,expected):
  r=t.read()
  print(label,r["status"],r["excluded"])
  assert r["status"]==expected
  return r["packet"]
 check("both","conflict")
 f=t.reports.pop()
 omission=check("omitted","review")
 f["current"]=False
 t.reports.append(f)
 check("flagged","review")
 t.reports.pop()
 t.diff["current"]=False
 check("sole-withdrawn","incomplete")
 t.reports.append(dict(t.diff,id="survivor",current=True,origins=["lab-e"]))
 check("surviving","review")
finally:
 t.doCleanups()
PY
```
