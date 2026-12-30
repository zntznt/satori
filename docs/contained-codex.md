# 5D.5C.2 · Contained Codex rehearsal

**This is not a launch permit.** The release can check a real subscription
and seal one exact request locally. Rehearsal mode never sends the frame.
[Live submission](live-codex.md) requires a new job and separate approval. A seal is a digest record, not encryption, a signature,
a delivery receipt or approval to dispatch.

Use the [disposable rehearsal procedure](worker-dispatch.md#runtime-rehearsal-and-resource-profiles-5d5c)
with an unused job and the reviewed native Linux/amd64 Codex executable.
For the connection step use:

```sh
scripts/check-codex --contained "$model" "$harness" "$job" "$consent_digest"
./satori work dispatch-status "$job" --json
```

Requires a trusted Bash, PATH and Bubblewrap (tested with Debian 0.12.0,
unprivileged user and mount namespaces). Without the flag the earlier
diagnostic is unchanged and **not confined**. Failure in contained mode
never selects the unconfined path. Installing a new Codex version requires
reviewing the binary and updating its SHA-256 pin in scripts/codex-box.
Do not take pins or executable paths from job data.

## What the boundary covers

- The server gets a fresh mount tree, PID, user, IPC and UTS namespaces,
  no capabilities, a cleared environment, private temporary storage and
  an empty read-only /work. The checkout, owner home, ambient configuration,
  host tools and job records are not mounted. Close unrelated inherited
  file descriptors before entering the namespace. The verified executable
  is mounted by descriptor, not looked up again by name.
- The trusted app-server still needs network access and its own login.
  The subscription branch exposes just its normal login file read-only,
  DNS resolver configuration and CA bundle in addition to the runtime.
  A login requiring a write or refresh can fail; do not copy credentials
  or retry unconfined. This is filesystem/process separation, not an
  outbound firewall, a VM, or protection against a malicious trusted server.
- The owner process retains the job lock only for local validation and
  publication. The same server pipe remains open between initial setup,
  the second Fleet and capacity check and refreshed account and provider
  windows. No fallback model or second thread. Request IDs 6 and 7 are
  refresh reads; 8 is the catalog; 5 is reserved for the unsent turn.
- The owner rebuilds the approved single-file projection and checks its
  digest, source, delivery, client, harness, clock, lease and cancellation.
  Only the hash of the exact frame, payload digest and setup claim go in
  guard-seal.json. The final local completion binds the seal. A changed or
  lost seal requires inspection. Never promote or retry a spent rehearsal.

## Evidence and remaining gate

Codeboy: real ChatGPT subscription, gpt-6.3-astra listed, local capacity
checked twice, account and quota read twice, matching sealed payload,
clean shutdown and no turn. A static offline canary checked separation
from an owner marker, checkout, job, environment and inherited descriptor.
The canary runs without a login or network. Offline faults cover a late
quota veto, cancellation and interruption. For reproduction, build the
[separate driver](coding-validation.md) and run tests/codex_boundary.py
with SATORI_TEST_DRIVER set; the namespace test needs static libc and cc.

The separate live route requires distinct owner approval binding the actual
assignment, exact release, contained route and one send. Keep the
reservation spent even on lost delivery, retain response and accounting
evidence separately, and verify termination and cancellation during a
turn. No production switch converts this rehearsal into a submission.

## Focused modularity audit

| Decision | Where it currently lives | Disposition |
|---|---|---|
| Resource thresholds and setup timeout | src/resources.blood | Existing reusable profile, frozen at approval. Keep independent of provider choice. |
| Task and verification | src/assignment.blood: assignment_for; src/adapter.blood: adapter_task | 5D.5C.3 adds [explicit single-file orders](work.md#prepare-a-coding-order) for review only. Only the original Candidate task has a verifier. |
| Native implementation and packaging | scripts/codex-box | Trusted Linux/amd64 adapter, not a universal worker assumption. Keep pin and mount policy out of job input. |
| Protocol and model listing | src/supervisor.blood, src/codex_connection.blood | Provider-specific. Do not bake Codex thread or plan names into general work records. |
| Response size and execution time | src/admission.blood, src/codex_adapter.blood, src/supervisor.blood, src/coding_process.blood | 4096 bytes and 80 seconds are coupled across terms, parser and supervisor. Future profiles may tighten them only once all enforcement points consume the same values. |
| Local wording correction | src/revision_policy.blood, src/controller.blood | Qwen order and filter-en-v1 belong to one capability, not global policy. Do not extend this route to hosted work. |
| Identity, immutable reservation, cancellation and no automatic retry | src/coding_guard.blood, src/codex_boundary.blood | Invariants. Never make these user-disableable profile fields. |
