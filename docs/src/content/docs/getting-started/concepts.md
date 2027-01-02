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

On a LAN, you connect machines without typing an IP address:

```sh
# On the first machine
fdc create --lan
fdc invite create --role client+worker   # In a second terminal

# On each new machine, with the key saved in join-key.txt
fdc join --lan --key-file ./join-key.txt --role client+worker
```

[Networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/) covers each step. Creating and joining a network this way needs Linux or macOS for now, because FDC can't store the private credentials on Windows yet.

Trusting a device and finding its address are separate. A join key handles trust, and network discovery handles addresses.

- **Join key.** An invitation with an expiry date and a set of permissions. You make one with `fdc invite create`, and a device uses it once with `fdc join` to check control's identity and get its own mTLS certificates. The key is the only trust anchor. Only devices you invite can join, so being on the same Wi-Fi isn't enough. A device can join as a `client` to send requests, a `worker` to share resources, or `client+worker` for both.
- **Network discovery.** How devices find addresses. It never establishes trust. With `--lan`, devices look up control's `.local` name over mDNS and [follow it when its IP address changes](/fdc-cli/networking-and-scale/networks-and-join-keys/#when-addresses-change). Authorized workers on the same LAN also find each other over mDNS. Beyond one LAN, or in configs you write yourself, workers can use DNS SRV or a static address.
- **Peer CA.** A network made with `--lan` has a separate certificate authority, `peer-ca-cert.pem`, for the data connections between machines. Control's own identity is checked against a different one, `ca-cert.pem`.
- **Gateway.** The address your app sends requests to. FDC can start one for a local client session, or you can run a standalone gateway to reach multiple clusters from one URL.
- **Relay.** A service you can run to connect devices that can’t reach one another directly. It passes encrypted inference traffic between them without reading its contents.

[Find a model](/fdc-cli/models/discovery-and-catalogs/), [load it on your workers](/fdc-cli/models/deploying-models/), and [check that it can take requests](/fdc-cli/workloads-and-security/diagnostics-and-observability/).
