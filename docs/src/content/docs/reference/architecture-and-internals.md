---
title: Architecture and internals
description: Understand FDC authority, admission, transport paths and component boundaries.
---

FDC connects the app you use to the machines that run your models. Follow a request through FDC to see which component handles each step and where to look when something goes wrong.

## From request to worker

```mermaid
flowchart TB
  accTitle: FDC request architecture
  accDescr: The client gets a route and a short-lived token from the gateway, whose Mixture-of-LoRAs router ranks models and adapters. The client takes both to control, which admits the request. Prefill workers hand their state to decode workers. An epoch fence in front of the workers drops packets from earlier assignments. Tokens return to the client through control.
  client[Client]
  subgraph edge[Gateway, optional]
    gateway[Route lookup]
    router[Mixture-of-LoRAs router<br/>ranks models and adapters]
    gateway --> router
  end
  subgraph cell[FDC cluster]
    control[Control admission<br/>access, capacity, placement]
    etcd[(etcd<br/>ownership and epochs)]
    fence{{Epoch fence<br/>drops packets from old epochs}}
    subgraph workers[Worker groups]
      direction LR
      prefill[Prefill workers<br/>read the prompt]
      decode[Decode workers<br/>tensor-parallel and MoE shards]
      prefill -->|KV state| decode
    end
    control <--> etcd
    control -->|assignment and its epoch| fence
    fence --> workers
  end
  client -->|1: asks for a route| gateway
  router -->|2: destination and token| client
  client -->|3: request| control
  workers -->|4: tokens| control
  control -->|5: streamed reply| client
  class prefill,decode vram
  class fence fence
```

Clients inside one cluster skip the gateway and start at step 3. Prefill and decode run on the same workers unless you [split them](/fdc-cli/models/execution-and-tuning/#split-prompt-reading-from-replies).

1. **Connect.** A client can reach control directly or use the local endpoint set up by `fdc run`. It can also ask a standalone gateway for a route across clusters. The gateway returns the chosen destination, compatible alternatives on that cluster, and a short-lived token for the client to take to control.
2. **Find a worker.** Control checks what the caller can access and finds a group of workers ready to serve the deployment. If the group has no room for interactive work, control can return a retryable `503`. [Background jobs with a deadline](/fdc-cli/workloads-and-security/deadline-jobs/) have their own scheduling path and an operation ID you can reuse when retrying.
3. **Run the model.** Workers load the model and use the hardware available to them. FDC can use CPUs, Apple Metal, and NVIDIA CUDA, and combine resources across devices. GPU memory can speed things up. Workers can also use system RAM, Apple unified memory, and SSD streaming when the model and backend support it.
4. **Return the result.** For a streaming API, the client receives pieces of the reply as they’re ready. Check worker and deployment readiness through the client API. Control and workers can also send telemetry in the background.

When workers share a request, they pass model data or request state over connections that verify both peers. One way FDC can divide the work is by splitting prompt reading and reply streaming across machines.

## Authority and data paths

Control uses etcd to keep track of deployments, identities, revisions, leases, and who owns each deployment. It keeps a separate, up-to-date view of worker load, readiness, and connectivity to decide where to send work. In v0.4, you can size the control service independently of the etcd voting group.

A cluster can only serve work while it can prove it still has permission. If a control server loses contact with etcd, in-flight work can continue only where valid authorization remains in place. A gateway’s cached view can help it choose a destination, while the cluster that owns the deployment makes the final decision.

Workers can stream replies without looking up every token in etcd. They use the approved data connection for that assignment, such as QUIC or TCP, or a supported path for nearby devices. If peers can’t connect directly, a configured [relay](/fdc-cli/networking-and-scale/self-hosted-relay/) can connect them. The inference data stays encrypted between the peers.

## Component boundaries

If you’re reading the engine source, these are the component names you’ll see. The `fdc-*` roles are written in Rust. Workers run the model itself through llama.cpp, which is C++, and the adapter tools are Python.

| Component | What it does |
| --- | --- |
| `fdc` and `fdc-connect` | Run the CLI, find integrations, start local client connections, read model catalogs, and handle release bundles. |
| `fdc-core` | Defines the engine’s rules for who can do what, where work can run, and how it accounts for resources. |
| `fdc-control` and `fdc-client` | Run the control service and provide the client for its versioned API. |
| `fdc-platform` and `fdcctl` | Start and manage processes on each operating system and provide operator commands. |
| `fdc-network` and `fdc-relay` | Connect authenticated peers, directly or through a relay. |
| `fdc-worker`, `fdc-runtime`, `fdc-devices`, `fdc-llama-sys` | Discover devices, set up models, and run them through the native inference backend. |
| `fdc-gateway` | Answers HTTPS route lookups using a directory of FDC clusters. |
| `fdc-adapter-tools` | Converts, combines, transfers, and evaluates adapters offline. |

The native inference libraries ship on the worker side. The lean CLI, relay, and gateway communicate with engine services over the network.

For hardware and tuning details, see [model execution](/fdc-cli/models/execution-and-tuning/). For how FDC authenticates connections, see [security and auth](/fdc-cli/workloads-and-security/security-and-auth/).
