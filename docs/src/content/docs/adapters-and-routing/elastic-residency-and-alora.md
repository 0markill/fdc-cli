---
title: Elastic residency and aLoRA
description: Track adapter registration, disk cache, memory residency and effective prefix reuse.
---

| Desired state | Meaning |
| --- | --- |
| `Registered` | The catalog knows the adapter artifact. |
| `Cached` | A worker keeps a verified disk copy for future preparation. |
| `Elastic` | Memory residency can be reclaimed when eligible within policy and physical accounting. |
| `Pinned` | An explicit residency commitment keeps the adapter loaded according to its assignment. |

Disk cache, memory residency and readiness are independent observations. For example, an elastic load can stay ready after its separate disk copy is dropped. Dispatch requires the exact active mixture to be ready. Eviction withdraws readiness, waits for active use and physical cleanup, and then returns the backing capacity.

The default cache placement is lazy. Eager placement targets selected worker pools. Fleet cache coordination coalesces duplicate materialization and prefers authorized peer copies before origin. Object-store throttling can defer fetches. The storage ledger also funds etcd, downloads and recovery headroom.

```sh
fdc adapter warm ADAPTER_ID --to-disk
fdc adapter inspect ADAPTER_ID
```

`warm --to-disk` parses but currently requires a compatible control client. Inspect reports the available adapter record and worker state.

## T6 effective prefix reuse

Activated LoRA starts taking effect at a declared invocation boundary. On an eligible path, FDC can reuse prefix work before that boundary across compatible aLoRA requests. Reuse is scoped to the effective model state and the actual compatible prefix. The engine covers hot reuse, cold restore and prefill/decode handoff for eligible cases.

Opt in at the top level of participating worker and control startup documents.

```toml
performance_enhancements = ["alora_effective_prefix_reuse"]
```

T6 is distinct from `exact_prefix_reuse`. Match enabled and disabled runs on the same model and workload before attributing a TTFT or throughput change to T6. The real-model graduation campaign remains pending.
