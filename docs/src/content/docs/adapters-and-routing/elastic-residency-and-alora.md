---
title: Automatic adapter loading and aLoRA
description: See how FDC loads and caches adapters and how aLoRA can reuse the start of a prompt.
---

FDC loads an adapter when you activate or warm it, keeps a verified copy on disk, and unloads idle adapters when policy lets it free the memory. With activated LoRA, or aLoRA, you can also keep the shared start of a prompt warm as you switch between compatible adapters.

## How workers load and unload adapters

| State | What it means for you |
| --- | --- |
| `Registered` | FDC knows about the adapter and where workers can find it. |
| `Cached` | A worker has a verified copy on disk that it can load later. |
| `Elastic` | The worker can unload the adapter once it's idle and policy allows it to free the memory. |
| `Pinned` | The adapter stays in memory as long as its assignment calls for it. |

By default, a worker caches a file the first time it needs it. You can also have selected worker pools cache files ahead of time. Workers share authorized copies, so the same file isn't downloaded over and over. If a store limits downloads, a worker waits its turn.

A disk copy and a loaded adapter have separate lifetimes. A worker keeps serving an adapter from memory after its disk copy is gone. Before unloading an adapter, FDC stops sending it new work, waits for active requests to finish, and then frees the memory. A request runs once a worker group has loaded the exact set of adapters it asks for.

Inspect the adapter to see its record and the state each worker reports.

```sh
fdc adapter inspect ADAPTER_ID
```

## Warm an adapter before you need it

Warm a registered adapter to get the download and load out of the way before traffic arrives. The base deployment has to be running.

```sh
fdc adapter warm ADAPTER_ID
fdc adapter warm ADAPTER_ID --to-disk
```

The first command loads the adapter into memory. With `--to-disk`, a worker saves a verified copy on disk and leaves model memory alone, so a later load skips the download.

Both return right away and print the state from before the request: `registered`, `cached`, `loaded`, or `ready`. Run the command again to check progress.

A warm adapter isn't pinned, so FDC can unload it when memory is needed. To keep it serving, [activate it](/fdc-cli/adapters-and-routing/mixture-of-loras/#activate-an-adapter-set).

## Reuse the start of a prompt with aLoRA

An aLoRA adapter takes effect only after a trigger in the prompt. Everything before the trigger is plain base-model work, so it's the same for every compatible adapter. When two requests start with the same instructions and document and then use different aLoRA adapters, FDC can read that shared part once.

The gain depends on how much text comes before the trigger and how many requests share it. Put the stable text first and the trigger as late as you can.

aLoRA reuse builds on `exact_prefix_reuse`, and both need a block size. Set all three in each participating worker config, with `performance_enhancements` at the top, before any table:

```toml
performance_enhancements = ["exact_prefix_reuse", "alora_effective_prefix_reuse"]

[process]
runtime_prefix_block_tokens = 64
```

Your list replaces the engine's defaults, so leaving out `exact_prefix_reuse` turns it off. If you already have a list or a `[process]` table, add these entries to it. FDC reuses prompts in whole blocks of `runtime_prefix_block_tokens`, and the value has to fit within `runtime_context_tokens`.

Add `alora_effective_prefix_reuse` to the list in each participating control config too, then restart the roles.

The next engine release turns on every safe optimization by default, as long as the settings it needs are in place. From then on, you can leave the list out and keep only the block size. [See the three modes](/fdc-cli/reference/configuration/#performance).

With a block size set, `exact_prefix_reuse` covers ordinary repeat prompts. To turn every optimization off for a baseline, set `performance_enhancements = []`. To see what the aLoRA setting adds, replay the same requests with and without `alora_effective_prefix_reuse` in the list and [compare the time to first token](/fdc-cli/models/execution-and-tuning/#measure-the-change).
