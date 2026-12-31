---
title: Architecture and internals
description: Understand FDC authority, admission, transport paths and component boundaries.
---

## From request to worker

1. A client connects to control directly, or reaches it via embedded loopback ingress or the standalone gateway. The gateway may select a route and hand control an ordered list of qualified alternatives with narrowed caller authority.
2. Control checks the deployment and authority, then admits work to an eligible prepared group. Interactive requests can receive an explicit retryable `503` when capacity is unavailable. Deadline jobs have a durable operation identity and their own scheduling path.
3. Workers perform model preparation and execution under admitted resources. When inference uses multiple workers, stage members exchange activations or request state on authenticated data links.
4. Control and worker expose readiness and outcome through the client API and emit bounded, asynchronous telemetry.

## Authority and data paths

etcd persists deployment, identity, revision, lease and ownership state. Control uses a separate view of current load, readiness and topology for placement. Fencing and independently valid authority govern what can continue if observations or store connectivity expire. At v0.4, the number of control instances is independent of the number of etcd voters.

Steady-state inference avoids per-token authoritative-store calls. Workers use the authenticated transport selected for their assignment, including QUIC or TCP and approved locality paths where eligible. A configured relay can join transport legs without accessing the inference payload.

## Component boundaries

| Component | Responsibility |
| --- | --- |
| `fdc` and `fdc-connect` | Operator CLI, plugin discovery, loopback sessions, catalog and distribution integration. |
| `fdc-core` | Domain contracts and ports for authority, readiness, admission, execution and resource ownership. |
| `fdc-control` and `fdc-client` | Control services and versioned client RPC access. |
| `fdc-platform` and `fdcctl` | Host/runtime platform support and operator control entry points. |
| `fdc-network` and `fdc-relay` | Authenticated transport bindings and optional relay service. |
| `fdc-worker`, `fdc-runtime`, `fdc-devices`, `fdc-llama-sys` | Worker preparation, execution, device discovery and pinned native backend boundary. |
| `fdc-gateway` | Scoped ingress, routing and federated cell directory consumption. |
| `fdc-adapter-tools` | Offline artifact conversion, composition, transfer and evaluation. |

The worker side owns native inference linkage. The lean CLI, relay and gateway distribution components use the engine’s typed network boundaries.

See [capacity and tuning](/fdc-cli/models/execution-and-tuning/), [trust domains](/fdc-cli/workloads-and-security/security-and-auth/), and the engine [qualification ledger](https://github.com/0markill/fdc/blob/main/docs/qualification/post-v-capacity-envelopes.md).
