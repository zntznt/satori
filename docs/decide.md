# Decide · one local operator

A decision records what the owner concluded about **one exact packet**. It
does not authorize retries, publication, or any other action. The CLI is the
only writer in this pilot. It targets Linux local filesystems with directory
locks, hard links and directory sync.

## Set up a store

Use a trusted account and a **new, dedicated directory outside the packet
and repository**. Keep using the same store for the project. Choose the
owner ID yourself, not from an untrusted report. For example, if you are
the designated `maintainer`:

```sh
store="$HOME/.satori-export-decisions"
mkdir -m 700 "$store" && printf '%s\n' maintainer > "$store/owner"
```

The CLI requires an absolute path without a trailing slash. It checks that
the final directory is not a symlink or the packet directory, disallows
group/other permissions, and compares the owner file with the agreement.
Keep the parent path trusted and stable. The owner ID is a label, not a
credential. **Anyone who can write the store can impersonate the owner.**
Do not give workers that access or run them as the owner. This pilot does
not authenticate a human, sign records, or detect deletion by the account.

## Review and decide

Run from a stable [packet directory](assess.md), using the installed binary
or its absolute path. Leave the input's `decision` null. Store mode refuses
embedded decisions rather than treating submitted material as authority.

```sh
satori assess --store "$store"
```

Check the evidence and the actual inputs. Only `review` is eligible. The
included export example is deliberately **incomplete**: it needs a genuine
comparison on the right revision first. Do not relabel stale evidence.

Copy the 64-character packet ID from the review you actually inspected.
Choose **one** outcome, with your reason. Never fetch a fresh ID inside a
submission script; that would skip review of intervening changes.

```sh
satori decide --store "$store" REVIEWED_ID accept "The control reproduces the reported difference."
# Alternatively:
satori decide --store "$store" REVIEWED_ID reject "The comparison does not explain the cause."
satori assess --store "$store" --json
```

Both commands support trailing `--json`. The report's `receipt` is null or
contains actor, packet, choice and reason. The reason must be nonblank and
at most 1,024 UTF-8 bytes. The literal --json is reserved. Do not include secrets: it appears in command
arguments, shell history, the record and output. Without `--store`, assess
continues to inspect only the supplied packet, not local decisions.

## What survives interruption?

- Writers lock the store directory **before** reading the packet and hashing
  the files again. A different ID, pending effect or unmet criterion blocks
  submission. The lock coordinates decision writers, not external editors.
  Work on a quiescent snapshot; there is no filesystem-wide transaction.
- One file per reviewed ID, named `<id>.json`, stores the receipt, not an
  archive of the inputs. Retain the reviewed files separately. A changed
  packet has another ID and does not inherit the old outcome.
- The writer syncs a new staging file, publishes it by a hard link that
  cannot replace another record, removes the temporary name and syncs the
  directory before reporting success. Store readers take a shared lock and
  sync before reporting a recovered decision. The reserved `.satori-decision.tmp`
  name is not a decision. A later write can unlink a leftover staging name
  without truncating a published record.
- After a lost reply or I/O error, inspect the same store. Retry only with
  the exact original ID, choice and reason. An identical submission returns
  the original receipt. A changed reason or opposite choice is refused.
  Corrupt records are not repaired automatically. No in-place amendments.

Run `python3 tests/decide.py -v` after the release build. Tests exercise fresh
processes, conflicting writers and simulated interrupted staging states,
not physical power failure.
