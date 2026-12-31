---
title: Execution and tuning
description: Match model placement and execution mode to real workload and worker capacity.
---

Start with the baseline backend and a representative request mix. Track time to first token (TTFT), inter-token latency, completion latency and useful throughput separately. Re-check correctness and resource limits when enabling an experimental enhancement.

| Path | What changes | What to inspect |
| --- | --- | --- |
| Split-stage inference | Model stages run on different workers and exchange activations across an assigned transport. | Stage readiness, link health, transport memory and inter-token latency. |
| Prefill/decode disaggregation | Prompt prefill and token generation use separately prepared roles and hand off request state. | Prefill backlog, handoff compatibility and delay before decode admission. |
| Ring context parallelism (Ring CP) | Workers cooperate on attention across prompt partitions. | Group membership, context shape, transport health and supported workload constraints. |
| MoE streaming | Eligible mixture-of-experts execution stages expert weights according to current demand and capacity. | Expert cache behavior, storage throughput and staging headroom. |
| Bounded SSD streaming | Workers stage eligible weights from disk within funded buffers. A placement preview may classify the model as `Resident`, `SsdStreamed` or `CannotFit`. | Disk budget, SSD I/O, cold readiness, staging buffers and live RAM for KV and workspace. |
| Speculative decoding | An eligible draft path proposes tokens for the target to verify. | Acceptance, delivered tokens, total useful throughput and resource occupancy for the exact model pair. |

The engine’s capacity ledger tracks authority, fleet, models, gateway, storage, relay and federation. Its automated results cover contracts such as storage reservations, eligible routing and authority fencing. Physical WAN, multi-GPU, SSD cold-load and cluster campaigns have distinct status. Use [release qualification notes](/fdc-cli/releases/whats-new/) when interpreting results.

## Experiment with configuration

Worker and control `[network]` settings accept `congestion_controller` (`cubic`, `new_reno`, `bbr`), `initial_congestion_window_bytes`, `initial_rtt_micros` and `segmentation_offload`. A custom initial window requires an explicit controller. Omitted values inherit the pinned transport settings.

Perf features are named at the top level in `performance_enhancements`. Follow the [configuration reference](/fdc-cli/reference/configuration/#performance) for concrete opt-in examples and the [observability guide](/fdc-cli/workloads-and-security/diagnostics-and-observability/) to compare measurements.
