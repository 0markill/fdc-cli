---
title: Automatic adapter loading and aLoRA
description: See how FDC loads and caches adapters and how aLoRA can reuse the start of a prompt.
---

FDC can keep frequently used adapters in memory, cache verified copies on disk, and unload idle adapters to free memory. With activated LoRA, or aLoRA, it can also reuse the start of a prompt when you switch between compatible adapters.

## How workers load and unload adapters

| State | What it means for you |
| --- | --- |
| `Registered` | FDC knows about the adapter and where workers can find it. |
| `Cached` | A worker has a verified copy on disk that it can load later. |
| `Elastic` | The worker can unload the adapter once it's idle and policy allows it to free the memory. |
| `Pinned` | The adapter stays in memory as long as its assignment calls for it. |

By default, workers cache files when they're needed. You can also arrange for selected worker pools to cache them ahead of time. Workers can share authorized copies to avoid downloading the same file repeatedly. If a store limits downloads, a worker may have to wait for its copy.

A disk copy and a loaded adapter have separate lifetimes. A worker can still serve an adapter in memory after its disk copy is gone. Before unloading an adapter, FDC stops sending it new work, waits for active requests to finish, and then frees the memory. Requests can run once a worker group has the exact set of adapters they need ready.

Inspect the adapter to see its record and any available worker state.

```sh
fdc adapter inspect ADAPTER_ID
```

:::note
`fdc adapter warm` validates the adapter and calls `ClusterControl/WarmAdapter`, which currently returns `Unimplemented` until `AdapterResidencyController` / `WarmHints` is wired into the deployment owner loop.

```sh
fdc adapter warm ADAPTER_ID --to-disk
```
:::

## Reuse the start of a prompt with aLoRA

An aLoRA adapter kicks in only after a trigger in the prompt. Until that point, the base model has done the same work for requests that share the same opening text and compatible model state. For example, if two requests start with the same instructions and document, FDC can reuse that work when they switch to different compatible aLoRA adapters.

This reuse can use saved prompt state already in memory or restore it when available. On supported setups, that state can also pass from the machines reading prompts to the ones streaming replies.

:::tip
To try this preview, add the following name to `performance_enhancements` at the top level of each participating worker and control config, before any tables. If you already have a list, add it to that list.
:::

```toml
performance_enhancements = ["alora_effective_prefix_reuse"]
```

The `exact_prefix_reuse` setting covers ordinary exact prompt reuse. The aLoRA setting adds reuse across compatible adapter requests before their triggers. To see what it changes for you, compare the same model and workload with the aLoRA setting enabled and disabled.
