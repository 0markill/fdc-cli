---
title: Adapter lifecycle
description: Register a LoRA adapter, check its status, and replace or remove it.
---

A LoRA adapter changes how a base model behaves using a small file of learned weights.

## The lifecycle at a glance

```mermaid
flowchart TB
  accTitle: Adapter lifecycle
  accDescr: Register or sync an adapter, warm it into memory or onto disk, then activate it under a public name. A replacement is prepared beside the version that is serving, and traffic switches in one step. Drain an adapter before you remove or prune it.
  register[Registered<br/>fdc adapter register or sync]
  disk[Cached on disk<br/>warm --to-disk]
  memory[Loaded in memory<br/>warm]
  serving[Serving under a name<br/>activate --as]
  candidate[Candidate prepares<br/>replace]
  ready{Every worker ready?}
  switched[New version serving<br/>activate --as names it again]
  drain[Draining<br/>active requests finish]
  gone[Removed<br/>remove or sync --prune]
  register --> disk --> memory
  register --> memory
  memory --> serving
  register -->|activate loads it for you| serving
  serving -->|new version| candidate
  candidate --> ready
  ready -->|not yet, current version keeps serving| serving
  ready -->|yes, switch in one step| switched
  serving -->|fdc adapter drain| drain --> gone
  class memory,serving,switched vram
```

Warming is optional. Activating an adapter loads it wherever it's needed. A name given with `--as` stands for exact files, so [give it to the new version](/fdc-cli/adapters-and-routing/mixture-of-loras/#give-the-set-a-model-name) after a replacement.

## Register and inspect an adapter

Put the adapter file somewhere the base deployment's workers can read it. Registration pins the exact file by its revision, hash algorithm, hash, and size. Replace the example IDs, hash, and byte length with your own values.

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

To update an adapter in place, inspect it and copy its record revision. Pass that value as `--expected-revision` so the replacement checks that the record hasn't changed since you looked. Workers that have the adapter loaded keep serving the current version while they prepare its replacement.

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

List your adapters in a TOML or JSON manifest and register them together:

```sh
fdc adapter sync ./adapters.toml
```

FDC checks the whole manifest first, then registers the adapters that are missing. If one is already registered with a different revision, hash, or size, sync stops before registering anything. Use `fdc adapter replace` for that one.

To make the manifest the full list, drain the adapters you've dropped from it, then sync with `--prune`:

```sh
fdc adapter drain OLD_ADAPTER_ID --deadline-millis 30000
fdc adapter sync ./adapters.toml --prune
```

FDC registers what's missing, then removes every adapter the manifest leaves out and prints each ID it deleted. Prune only touches base deployments that appear in the manifest. If a leftover adapter isn't drained, prune stops before removing anything from that base and tells you which one to drain.

Next, [tell your cluster which adapters to load](/fdc-cli/adapters-and-routing/mixture-of-loras/).
