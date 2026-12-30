# What this experiment can establish

The adversary is an unreliable **scripted pipe peer**, not a hostile host. Tests send synthetic text. The initial brief, the question, and potentially even the answer can contain misleading instructions. The controller transports them as data. It does not execute them, retrieve referenced material or decide whether the answer is true.

| Boundary | Assumption | Observation or refusal |
| --- | --- | --- |
| Steward → directory | Trusted author, unique canonical directory per reader, private stable parents, no concurrent input edits. Permit and text are local files. | Check exact ID and reader, input digest, expiry, limits and booleans. A hash detects drift against a trusted record, not forgery. |
| Controller → simulator | Harness already exists; "start" means the first protocol frame, not a real process launch. | Refuse before start on a bad assignment. Never put case text in start. Wait for the exact synthetic ready policy before turn. |
| Correlation | One dedicated pipe per exchange. Thread and turn labels are constants local to the pipe. | Reject mismatched frames. There is no authentication or multiplexing. A preloaded reply cannot establish actual provider behavior. |
| Local storage | Cooperative writers share one directory inode. Local filesystem supports locking, hard links, file and directory sync. | Reserve before sending, preserve partial records and refuse reuse. A copied directory, rollback, malicious writer or unsynced storage stack is outside the claim. |
| Clock and cancellation | Trusted wall clock; steward controls cancellation. | Recheck before transmission. Expiry is a send deadline, not a guarantee an accepted request stopped. The external driver bounds stalled reads. |
| Continuity | Independent fixed assignments; four initials before any follow-up. | Revalidate all four locks. Forward only the matching case, answer and question. A marker inside already approved text is not automatically detectable. |
| Completion | One terminal reply, reported usage and matching completion in order. | Preserve reported usage separately. Digest links do not make a measurement truthful. Events after done are outside the simulated exchange. |

## What stays closed

- No actual inference, user account, deployment, provider settlement, environment provisioning or enforcement of host policy. A Boolean is a fixture, **not** proof of a billing or isolation guarantee.
- The simulator has no claim to protocol compatibility. A future live adapter would need an independent assessment of executable identity, host containment, managed hooks, approved subscription authentication, route, effective settings, event vocabulary, egress, resource limits and uncertain expenditure. Do not connect these pipes to a live harness.
- A reader ID is a namespace, not an authenticated human or a statistical sample. This is not the reader study. It neither changes its protocol nor measures human effort.
- Timeout, abnormal exit or missing commit evidence after reservation means **inspect; do not retry**. A missing usage record is not evidence of zero spend. An existing complete trio after an interrupted return should be verified rather than overwritten.

See the [frozen contract](contract.md) for the exact wire and [design decisions](decisions.md) for scope.
