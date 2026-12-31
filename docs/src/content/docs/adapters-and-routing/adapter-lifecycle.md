---
title: Adapter lifecycle
description: Register, inspect, replace, drain and remove LoRA artifacts.
---

Register a compatible adapter against a serving base deployment. The registry tracks its artifact revision, digest and size. Registration makes it available for later activation.

```sh
fdc adapter register ADAPTER_ID --base DEPLOYMENT_ID \
  --revision adapter-r1 --digest-algorithm sha256 --digest ADAPTER_SHA256 \
  --byte-length ADAPTER_BYTES --source models:adapters/adapter.gguf \
  --label task=coding
fdc adapter list
fdc adapter inspect ADAPTER_ID
```

Repeat `--source ROOT:PATH` for fallback locations, `--label KEY=VALUE` for labels and `--annotation KEY=TEXT` for descriptive metadata. If an adapter was trained against the source of a quantized conversion, supply all three `--base-model-revision`, `--base-model-digest-algorithm`, `--base-model-digest` flags. The matching vocabulary digest pair is `--expected-vocabulary-digest-algorithm` and `--expected-vocabulary-digest`.

## Replace or remove

```sh
fdc adapter replace ADAPTER_ID --expected-revision RECORD_REVISION \
  --revision adapter-r2 --digest-algorithm sha256 --digest NEW_SHA256 \
  --byte-length NEW_BYTES --source models:adapters/adapter-r2.gguf
fdc adapter drain ADAPTER_ID --deadline-millis 30000
fdc adapter remove ADAPTER_ID
```

`--expected-revision` guards against replacing a record that changed since inspection. The replacement is prepared alongside the current artifact on groups keeping it; the current one remains in service until the replacement is ready for the switch. Drain waits for held residency to clear before removal.

## Bulk sync

`fdc adapter sync <path> [--prune]` is the CLI surface for bulk reconciliation. The current argument is a filesystem path, and the handler returns the compatible-control-client error. An `s3://` bulk sync and automatic pruning are therefore unavailable through this frontend. Use explicit registration and drain/remove while the sync binding is pending.

Continue with [mixture activation and routing](/fdc-cli/adapters-and-routing/mixture-of-loras/).
