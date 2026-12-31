---
title: Concepts
description: Understand clusters, workers, roles, admission and the network entry points.
---

FDC runs models with the computers you give it. Here’s what each piece does, from a single computer to several connected clusters.

## What runs your model

- **Host.** A computer running FDC services. You can start a control service and a worker together on the same host.
- **Worker.** The program that loads models and does the math. It reports what CPU, GPU, memory, and disk space it can use.
- **Control service.** The program that tracks workers and models and decides where to send requests. It stores shared cluster records in etcd, a separate service.
- **Cluster.** A group of workers managed by control. When several clusters connect, each deployment still belongs to its home cluster.
- **Deployment.** A named version of a model you want to serve. A worker group is ready once it has prepared the model and can take requests.
- **Adapter.** A small set of extra weights that gives a compatible base model a specialty, such as reviewing code. Workers prepare the specific adapters you want to use together.

## How devices and clients connect

- **Join key.** An invitation with an expiry date and a set of permissions. A device can join as a `client` to send requests, a `worker` to share resources, or `client+worker` for both. Joining with a key from the CLI is coming in a future release.
- **Gateway.** The address your app sends requests to. FDC can start one for a local client session, or you can run a standalone gateway to reach multiple clusters from one URL.
- **Relay.** A service you can run to connect devices that can’t reach one another directly. It passes encrypted inference traffic between them without reading its contents.

[Find a model](/fdc-cli/models/discovery-and-catalogs/), [load it on your workers](/fdc-cli/models/deploying-models/), and [check that it can take requests](/fdc-cli/workloads-and-security/diagnostics-and-observability/).
