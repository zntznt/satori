# Offline pilot · can a model find a column move?

**Keep this check deterministic.** In the single recorded CPU trial, the model
selected a real column but reversed its direction. The independent verifier
rejected it. No hosted model turn was dispatched. This is a local comparison,
not a test of Codex, subscription billing, or the quality of models generally.

| Observation | Result |
| --- | --- |
| [Baseline](../../examples/export/baseline.csv) → [candidate](../../examples/export/candidate.csv) | `id,name` → `name,id` |
| Direct one-based lookup | `id` 1 → 2; `name` 2 → 1 |
| [Model output](result.json) | `name` 1 → 2, incorrect |
| Runner elapsed | 5,433 ms including process startup and weight loading |
| New supported information | None. The cause is still unknown. |

One earlier direct lookup took about 0.01 ms after preview extraction. That's
not an end-to-end benchmark. The stronger result is structural: the allowed
answer can only describe one move, while the verifier already has enough
information to enumerate them all. Do not spend inference on this subtask.

## What actually ran

A separate operator-initiated Blood command used the same pinned export
brief and verifier as the supervised contract. The prompt used ChatML.
A grammar fixed the JSON structure, packet ID and claim type. The model
chose the column and both positions. No examples or correct positions were
provided. One CPU thread, greedy sampling, seed 1, context 1024, up to 128
generated tokens, 60-second child timeout. No retry.

The original CLI rejected the raw response, which ended with the runner's
` [end of text]` marker. Removing only that suffix and passing the JSON to
`satori verify` independently returned **unsupported claim**. The parser now
handles this transport suffix explicitly and records the verdict. The original
result is retained without that new field. Regression tests replay that
answer and a correct counterexample; neither needs a model.

## Reproduce on Linux x86-64

Use only a trusted operator-provisioned runtime outside the repository.
The runtime path selects a native executable, not a sandboxed plugin.
Verify both downloads against the upstream release metadata before extracting:

- [llama.cpp b13758, Ubuntu x64](https://github.com/ggml-org/llama.cpp/releases/tag/b13758):
  `llama-b13758-bin-ubuntu-x64.tar.gz`, SHA-256
  `56acd04ffc0ed905ea639169f116025f00704fed52ec8e4b8aafea79075608db`.
- [Qwen2.5-0.5B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67):
  `qwen2.5-0.5b-instruct-q4_k_m.gguf`, SHA-256
  `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.

Place the extracted binaries and libraries under `$runtime/bin` and the weights
at `$runtime/model.gguf`. Use an absolute path. With Blood 0.0.25 and
`/usr/bin/enosys` installed, from the repository root:

```sh
blood build --release -o satori
python3 tests/local_trial.py -v
# The following optional step actually runs local inference.
trial=$(mktemp -d)
(cd examples/export && ../../satori local-trial "$runtime" "$trial" </dev/null)
```

The process gets a minimal environment, offline mode, no tool interface and
a syscall filter blocking socket, connect and io_uring_setup. This does not
isolate the filesystem or make untrusted binaries safe. The trial used an
external memory limit of 1,400 MiB. No model weights ship in this repository.

The operator supplies an empty private directory per approved experiment.
The controller syncs a local claim before execution and refuses reuse even
after interruption. Exit 0 means corroborated, 3 means unsupported or malformed,
2 signals invalid input or runner failure. Check the directory after any error.
Neither this record nor a correct move accepts the objective or grants work.
This experiment cannot settle, renew or dispatch a hosted turn.
