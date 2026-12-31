---
title: Concepts
description: Understand cells, workers, roles, admission and the network entry points.
---

| Term | Meaning |
| --- | --- |
| Cell | An authority boundary for deployments, workers, identities and requests. A federated deployment retains an authoritative home cell. |
| Control plane | Accepts client and operator calls, consults etcd for authoritative state and admits work on eligible worker groups. High-rate observations such as current device load are freshness-scoped soft state. |
| Worker | Discovers permitted hardware, prepares artifacts and executes assigned stages. Compute, memory, storage and transport are accounted for when a group is prepared. |
| Join key | An expiring, scoped `JoinKeyV1` ticket. Redemption binds credentials and roles to a durable device identity using a five-step protocol. |
| Role | `client` may request inference, `worker` contributes resources, and `client+worker` requests both grants. |
| Adapter | A versioned weight delta attached to a compatible base. Readiness applies to the exact active mixture. |
| Gateway | Client-facing ingress and routing. Embedded loopback supports local integration sessions. Standalone ingress can route across cells under narrowed authority. |
| Relay | An optional self-hosted transport hop for paths that cannot connect directly. It forwards opaque inference streams and separates bootstrap authority from inference authority. |

The control plane distinguishes an accepted deployment record from a live group. A group becomes ready after workers have prepared and admitted its resources. Use [model discovery](/fdc-cli/models/discovery-and-catalogs/) to find candidates, [deployment](/fdc-cli/models/deploying-models/) to record intent and [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/) to check the live path.
