# Continue work across sessions

A checkpoint freezes the **next unsent task**, not the model's session.
Use it to leave a job prepared and reopen it later. It does not pause work,
transfer a reservation, extend a deadline or choose a different provider.

## Save and reopen

Save an original assignment (**C**) or a kept-input assignment (**I**).
Before sending it, run:

```sh
./satori work checkpoint STORE ID
./satori work resume-checkpoint STORE ID KEY
```

Substitute the absolute workspace path, assignment ID and printed SHA-256
key. The first command also accepts `--json`. Repeating it returns the
same key for unchanged, still eligible work. The second command is
interactive: review the source, references, route and terms again.
Only a fresh `send ID` can start the existing contained Codex adapter.
Cancellation leaves the job unreserved. As with **J**, this is a direct
dispatch, not a scheduled batch. Use **W** to enforce schedule gates.

The private `STORE.jobs/ID/checkpoint.json` contains the task, input text,
instructions, output rules and schema, original packet digest and deadline.
It can contain sensitive project data. Keep it private with the workspace;
do not upload it. It has no credential, model selection, permission or
private conversation history added by Satori. The key checks identity,
not authorization. The file alone cannot restart a job on another machine.

On reopen Satori reconstructs the task under the job lock. Changed source,
stale references, insufficient time, an active background handoff for that
job, a reservation, cancellation or return evidence prevent reopening.
The lock is released before user interaction; the normal approval and
submission checks still run. No replay after uncertain delivery. Inspect
**J** for a reserved job. For a finished draft, review it and use **I**
to carry selected work into a fresh assignment instead.

## Continue after a confirmed unsuccessful turn

The overview shows up to three interrupted jobs in ID order, independently
of the review filter. Enter the whole shortcut (for example **J1**) to
inspect one. Plain numbers still open registered reviews. **R** refreshes
the list, and **J** (Saved jobs) lets you look up any job by ID.

Select a job marked **stopped without answer**.
If the task still qualifies, press **C** to create a local checkpoint. Press
**B** instead to leave the original alone. Once prepared, choose:

- **D** to review Codex subscription dispatch. The normal capacity checks
  and `send ID-next` confirmation still apply.
- **A** to inspect the paid DeepSeek request, only when routing, the job
  allowance and budget permit it. This still requires the dedicated
  credential and a separate typed spending confirmation.
- **B** to leave the successor saved. Return through **J** and select
  `ID-next` to see the current options again. A saved successor replaces
  the original interruption on the overview; **J** retains both jobs.

The equivalent non-interactive preparation command is:

```sh
./satori work continue STORE ID --json
```

This creates one local job named `ID-next` and returns its checkpoint key.
Use the new ID and key with `work resume-checkpoint` or the separate
[DeepSeek handoff](deepseek.md). Review the new route and permissions:
job-specific settings may differ. Nothing is sent by `work continue`.
If the successor already exists, inspect **J**; don't delete it to retry.

The new assignment retains the target, objective, constraints, acceptance,
original deadline and any still-current kept drafts. The original turn
stays spent; no billing decision, approval or chat state transfers.
The local `continuation.json` links the new job to its parent's packet
and closing receipt. Only original edits and kept-input assignments qualify.

Recovery requires a matching acknowledged Codex turn ending in **failed**
or **interrupted** without a final answer, a clean failure receipt from
this version, and current inputs. A timeout, disconnect, cancellation,
older generic failure, mismatched turn or returned answer does not qualify.
This is not mid-generation resume. No partial text is forwarded.

## Offline response compatibility

```sh
./satori work check-response STORE ID KEY /absolute/path/fixture.json --json
```

For a prepared checkpoint, validate a local, non-streaming text fixture
using a subset of the [DeepSeek chat completion format](https://api-docs.deepseek.com/api/create-chat-completion/).
Use one assistant choice at index zero, finish reason `stop`, and a message
with just `role` and `content`. Content is a JSON string containing the same
four edit fields as the Codex adapter: id, before, after and evidence.
Truncated answers, tool calls in the message and invalid edits are rejected.
The result is a hypothetical replacement digest. No registration, provider
contact, execution or billing occurs. This checks format and edit semantics,
not provider identity, model quality, or applicability of the draft.

## Routing boundary

The default resume path is subscription-only. A capacity or quota hold
is not permission to switch providers. The [paid adapter](deepseek.md)
requires a separate per-job opt-in and a workspace budget. Unknown
charges remain held.
A provider-specific thread, hidden reasoning and cache hits are not durable
state. Compare future routes on the same pinned inputs and edit criteria;
track rejected answers, first-pass quality, latency and actual charges
separately, not just a successful response.

## Choose and explain a workspace route

Run `./satori work route STORE ID [--json]` on a current unsent original
or kept-input job with saved Codex settings. This checks the candidate,
Fleet, local headroom, and whether a local coding plan can be constructed.
It does not contact the model, reserve a turn, confirm account entitlement
or guarantee that the model will be available. Exit 0 means candidate,
3 means hold, and 2 means invalid or unavailable inputs.

The optional policy lives at `STORE.jobs/.routing.json`. Start from
[the example](../examples/work/routing.json) and replace the model
placeholder with the exact subscription model before installing it.
The example lists DeepSeek to demonstrate a skipped route, **not**
to authorize API calls. No API keys belong in either settings file.

- List up to 32 rules in priority order. `jobs: []` allows all IDs;
  otherwise only exact listed assignment IDs match. `capabilities` must
  explicitly include the task: `edit` for original work, `reference` for
  one kept draft, `synthesis` for multiple, `revision` for a hosted
  revision or `review` for an opinion. Names are case-sensitive.
- Only `codex` participates in ordinary dispatch. Its first matching rule selects the
  exact model in place of the default, using the existing harness and
  resource profile. Other providers are skipped with a reason. No match
  (including an empty rule list) holds the job. A capacity refusal does
  **not** try another model. Unknown fields or malformed policies fail closed.
- The optional policy adds a Fleet and local capacity check before preview
  and again before consent. The lower of the profile and policy
  `stop_at_percent` applies to this check. A value of 70 holds at 70% used,
  leaving 30% in reserve. This is not a token reservation or money budget.
  The supervisor still enforces its own independent checks.
- Workspace launches, including checkpoint resume and detached work, pin
  the policy bytes. Changing a policy stops unreserved work at recheck; it
  does not revoke a turn already sent. Removing the file restores the
  original subscription behavior for future previews. To hold all new
  work, install an empty rule list instead.
- These preferences apply to workspace dispatch, not independent low-level
  CLI grants. A recommendation never carries approval. Paid inference requires a
  [separate interactive handoff](deepseek.md), never automatic fallback.
