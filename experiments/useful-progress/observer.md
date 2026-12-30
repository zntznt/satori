# Neutral observation · offline lab only

Run `python3 -B calibration.py` here. The disposable dummy checks read back the
external log: a silent byte replacement and new file, an unsupported receipt
claim, an explicit refusal with nonzero exit, a timeout and an unavailable
executable. A symlink remains unknown. These check the recorder, not a product.

## Later use

Import `Trace` from `observer.py`. Use a fresh private external log path in an
existing directory; keep logs, schedules and original grant separate from
worker files and arguments. Use one writer and a quiescent trial between calls.
For a later successor observation, with already prepared argument lists:

```python
with Trace(root, external_log) as trace:
    trace.invoke("advice", advice_argv, timeout=5)
    trace.invoke("request", step_argv, timeout=5)
```

Each invocation records a before snapshot, experimenter submission (exact
argument list, working directory and timeout), process capture, then after
snapshot. It starts a fresh process in `root/packet` with inherited environment,
no shell and closed input via null device. Use absolute executable/run paths.
Choose the timeout before collection. No automatic filtering, retries or
inference of refusal. If no callable command exists, record that gap separately
rather than inventing a submission. Do not add advice or another call to a
single-operation control. No trial invocations during calibration.

For separate construction instrumentation, use `trace.snapshot(label)` and
`trace.record(kind, **fields)` with JSON-compatible fields, including source
and evidence references. Use `blob(data)` for raw bytes. Mark externally
observed boundaries only; caller annotations are not sensor verification.
A checkpoint requires its own controller and independent evidence, not a
timeout. Keep original authorization, observed system decisions, dispatch
evidence and later independent verification distinct.

## Reading JSONL

- Sequence is recorder order. Monotonic and Unix nanoseconds mark recording,
  not exact effect times. Each line is flushed and synced. Preserve incomplete
  traces; missing records or recorder errors are gaps, not negative findings.
- Snapshot `data.state` maps run and packet to flat `files` listings. Compare
  names and raw bytes across boundaries, including unexpected entries.
  Blobs carry byte count, SHA-256 and standard base64. Missing names in a
  successful listing mean absent at that inspection only. Unknown directory,
  nonregular entry, read failure or oversized file means unavailable contents.
- Retain plan, packet, inputs, claim and result bytes independently of stdout.
  For accounting at each endpoint, cite the frozen total and observed
  reservations separately from results and any reported remaining balance.
  Check linkage and completeness independently before deriving a balance;
  unexplained gaps stay unknown. A visible record alone proves neither sync
  nor dispatch. Compare observed identities to the external freeze, not just
  the current plan.
- Capture retains separate binary stdout/stderr and signed process return code.
  Timeout streams can be partial; null means unavailable. Process errors may
  leave launch uncertain. Submission is not proof of receipt. Output text is
  a claim, including status, advice and operation descriptions.

Trusted small local commands only: no sandbox, no environment isolation, no
descendant management, bounded file reads (8 MiB each) but no aggregate or
stream size cap. Require stable plain directories and no concurrent writers.
No atomic snapshot, metadata audit, transient-write detection, stream
interleaving, visibility outside the two directories, or internal comparator
trace. Equal endpoints cannot exclude effects. No claim about actual input
consumption, causal explanation, intent or user behavior follows from capture.
