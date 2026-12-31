---
title: Overview
description: Run inference using the compute, memory, storage and network available to your fleet.
---

FDC runs model inference across heterogeneous machines. The engine discovers permitted CPU and accelerator devices through the worker backend registry. Metal on Apple Silicon, CUDA on compatible NVIDIA hosts, other available ggml backends, CPU execution, system RAM, and local storage all contribute where the execution path supports them.

GPU memory can improve placement and throughput. CPU and unified-memory execution are first-class options. Where the model and worker support bounded SSD streaming, the worker can keep selected weights on disk and stage them within its storage and memory budget. It still needs working memory for compute, staging and request state such as the KV cache.

| Topology | Use it when | Set up |
| --- | --- | --- |
| One machine | You want a local inference endpoint or a development cell. | Run control and worker on the same host. Use a [managed local configuration](/fdc-cli/getting-started/quickstart/). |
| LAN | You want additional compute behind a trusted network boundary. | Configure worker and control endpoints that can reach one another and enroll authorized devices. See [networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/). |
| Internet or multiple cells | Direct addresses are unreachable or you operate several cells. | Configure the [self-hosted relay](/fdc-cli/networking-and-scale/self-hosted-relay/) for the link or a [federated gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) for cross-cell ingress. |

Start with a small model and confirm a ready group before increasing context, concurrency or model size. Model discovery, host capacity and readiness describe different conditions. A catalog entry establishes that a model was found. Readiness establishes that a worker group is prepared for that deployment.
