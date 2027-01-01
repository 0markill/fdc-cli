---
title: Adapter lifecycle
description: Register a LoRA adapter, check its status, and replace or remove it.
---

A LoRA adapter changes how a base model behaves using a small file of learned weights. Register it with FDC so you can load it for a deployed model, then update or remove it as your needs change.

## Register and inspect an adapter

Use a compatible base deployment and put the adapter file somewhere its workers can read it. Registration tells FDC which exact file to use. It records the revision, hash algorithm, hash, and file size. Replace the example IDs, hash, and byte length with your own values.

```sh
fdc adapter register ADAPTER_ID --base DEPLOYMENT_ID \
  --revision adapter-r1 --digest-algorithm sha256 --digest ADAPTER_SHA256 \
  --byte-length ADAPTER_BYTES --source models:adapters/adapter.gguf \
  --label task=coding
fdc adapter list
fdc adapter inspect ADAPTER_ID
```

After registration, the list includes your adapter. Inspect it to check the recorded file details and see any worker state FDC has for it.

Give workers backup locations by repeating `--source ROOT:PATH`. Use repeatable `--label KEY=VALUE` to group adapters and `--annotation KEY=TEXT` to add notes.

If you trained the adapter on the original model before converting that model to a smaller, quantized format, identify the original model. Pass `--base-model-revision`, `--base-model-digest-algorithm`, and `--base-model-digest` together. If you need to check the model's vocabulary too, supply `--expected-vocabulary-digest-algorithm` and `--expected-vocabulary-digest` together.

## Replace or remove

To update an adapter in place, inspect it and copy its record revision. Pass that value as `--expected-revision` so the replacement checks that the record hasn't changed since you looked. Workers that have the adapter loaded can keep serving the current version while preparing its replacement.

```sh
fdc adapter replace ADAPTER_ID --expected-revision RECORD_REVISION \
  --revision adapter-r2 --digest-algorithm sha256 --digest NEW_SHA256 \
  --byte-length NEW_BYTES --source models:adapters/adapter-r2.gguf
```

To remove an adapter, drain it first so workers can stop using it and free its memory. Run remove after the drain succeeds.

```sh
fdc adapter drain ADAPTER_ID --deadline-millis 30000
fdc adapter remove ADAPTER_ID
```

## Bulk sync

Bulk sync is meant to reconcile multiple adapter records from a local file. The CLI form is `fdc adapter sync <path> [--prune]`. Pruning would also remove entries left out of the file.

:::note
`fdc adapter sync ./adapters.toml` validates TOML/JSON adapter manifests and registers missing adapters. `--prune` fails closed until `ListAdapters` and `DeleteAdapter` carry an inventory-wide CAS revision.
:::

Next, [tell your cluster which adapters to load](/fdc-cli/adapters-and-routing/mixture-of-loras/).
