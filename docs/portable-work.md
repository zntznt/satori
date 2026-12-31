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

The only live resume path is the existing subscription-only adapter. A
capacity or quota hold is not permission to switch providers. Before a paid
adapter is eligible it needs its own disclosure, allowed data classification,
an explicit per-job and shared spend ceiling, worst-case reservation before
sending, and usage reconciliation. Unknown charges must not free budget.
A provider-specific thread, hidden reasoning and cache hits are not durable
state. Compare future routes on the same pinned inputs and edit criteria;
track rejected answers, first-pass quality, latency and actual charges
separately, not just a successful response.
