---
title: Hosts and hardware
description: See what hardware can run your models, start workers, and set resource limits.
---

FDC runs models on a CPU and speeds up with each layer that fits in GPU memory (VRAM).

## Choose a layout

**Home or office LAN.** One machine runs control, and the others join as workers. You don't type an IP address or edit a config file:

```sh
# On the machine that runs control
fdc create --lan
fdc invite create --role worker          # In a second terminal

# On each worker, with the key saved in join-key.txt
fdc join --lan --key-file ./join-key.txt --role worker
fdc host start --config ~/.fdc/hosts/default/host.toml
```

mDNS finds the machines, and the [join key](/fdc-cli/networking-and-scale/networks-and-join-keys/) decides which ones to trust. Workers and clients [keep up when your router changes an address](/fdc-cli/networking-and-scale/networks-and-join-keys/#when-addresses-change), over IPv4 or IPv6. Everything connects directly, so passing data between one model's layers adds only your LAN's latency.

Managed `fdc create` and `fdc join` need Linux or macOS. Private credential storage for them isn't implemented on Windows yet.

```mermaid
flowchart LR
  accTitle: Home LAN layout
  accDescr: A laptop sends requests to a desktop that runs control and a GPU worker. A Mac and a CPU server on the same network connect directly as workers.
  laptop[Laptop<br/>fdc run]
  subgraph lan[One LAN, direct connections]
    desktop[Desktop<br/>control and GPU worker]
    mac[Mac<br/>worker]
    server[CPU server<br/>worker]
    desktop <--> mac
    desktop <--> server
    mac <--> server
  end
  laptop --> desktop
  class desktop vram
```

**Across the internet.** When machines sit behind NAT, each one dials out to a [relay you run](/fdc-cli/networking-and-scale/self-hosted-relay/). The relay passes encrypted traffic along and can't read it. Keep each model's layers on one side. A relayed hop adds two trips across the internet to every token, so throughput depends on link latency and bandwidth.

```mermaid
flowchart LR
  accTitle: Internet layout with a self-hosted relay
  accDescr: Home workers behind NAT and cloud workers each open an outbound connection to a relay on a small public server. Traffic stays encrypted from end to end.
  subgraph home[Home, behind NAT]
    control[Control]
    homegpu[GPU worker]
    control <--> homegpu
  end
  relay[Your relay<br/>small public server]
  subgraph cloud[Cloud]
    cloudgpu[GPU worker]
  end
  home -->|dials out| relay
  cloud -->|dials out| relay
  class homegpu,cloudgpu vram
```

**Spot GPUs on Kubernetes.** Control and etcd stay on a small on-demand pool. Workers run on cheap spot nodes and [hand their replies over](/fdc-cli/deployment/spot-and-elastic-scaling/) when a node is reclaimed.

```mermaid
flowchart TB
  accTitle: Kubernetes layout with a spot pool
  accDescr: Clients ask a gateway for a route, then send requests to control. Control and etcd run on an on-demand node pool. GPU workers run on a spot pool and save encrypted checkpoints to a shared bucket.
  clients[Clients]
  subgraph k8s[Kubernetes cluster]
    gateway[Gateway]
    subgraph ondemand[On-demand pool]
      control[Control]
      etcd[(etcd)]
      control <--> etcd
    end
    subgraph spot[Spot pool]
      direction LR
      one[GPU worker]
      two[GPU worker]
      three[GPU worker]
      one <--> two
      two <--> three
    end
    control <--> spot
  end
  bucket[(Checkpoint bucket)]
  clients -->|route lookup| gateway
  clients -->|requests| control
  spot <-->|encrypted checkpoints| bucket
  class one,two,three vram
```

## Start and check a host

See how many logical processors this machine has. `--compare` adds a reminder that comparing backends takes measurements from connected workers.

```sh
fdc host preview --compare
```

Start the services in a host config, either one you wrote or the one `fdc join` saved in `~/.fdc/hosts/default/`. The host runner stays in the foreground, so open a second terminal to list workers in your current context.

```sh
fdc host start --config ./config/host.toml
fdc host status
```

Before stopping a worker, drain it to give active requests time to finish. Replace `WORKER_ID` with the ID from the worker list. This example gives the worker a 30-second grace period.

```sh
fdc host drain WORKER_ID --deadline-millis 30000
```

If you run the worker through systemd, launchd, or the Windows Service Control Manager, stop it through that manager after draining.

## Placement and limits

Workers discover the CPU and supported accelerators in your build, including Apple Metal and NVIDIA CUDA when available. FDC spreads work across devices and machines based on the memory and speed each one reports and how fast the links between them are. Devices that share unified memory draw from the same pool.

If a model doesn't fit in your workers' memory, FDC doesn't load it. Add a worker, or [turn on SSD streaming](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory) for Llama and Qwen3.5 models.

To cap a worker's memory or disk use, set `[resources].max_memory_bytes` and `[resources].max_storage_bytes` in its config, then restart that role. The host runner's role-specific `memory_bytes` sets a separate limit for the worker or control process. `fdc host preview` doesn't read these caps. Workers, the host runner, and the OS still enforce them.

To change the limits of a running host, or to drain and stop it, run these on the host itself as the user that started it:

```sh
fdc host limits --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
fdc host stop
```

Both act on the host that `fdc create --model` set up in your active context. For a host started from your own file, add `--config ./config/host.toml`.

## Multi-GPU and mixed hardware

One machine can mix GPUs from different vendors. Take a desktop with NVIDIA, AMD, and Intel GPUs and 32 GB of system RAM. FDC attaches the [matching backend bundles](/fdc-cli/getting-started/installation/#gpu-drivers-and-backend-bundles) side by side, then works out what each device can hold. The [bundles you can get](/fdc-cli/releases/downloads/#backend-bundles) depend on your release and target.

**Each card's VRAM counts once.** Two backends can see the same card, such as CUDA and Vulkan on one NVIDIA GPU. FDC matches them by the card's physical PCI identity, so its VRAM isn't counted twice. If one backend's view of a card hasn't qualified, it can't shrink the usable VRAM of a backend that has, and it can't add a memory pool that doesn't exist.

**Discrete GPUs keep VRAM apart from system RAM.** Each discrete GPU has its own VRAM pool. Discrete backends refuse host-RAM fallback modes that FDC can't attribute, so a VRAM allocation can't silently spill into system RAM that FDC hasn't charged for. Integrated GPUs and Apple Silicon share the host RAM pool with CPU layers. On the desktop above, an integrated GPU and any CPU layers would draw from the same 32 GB.

**Each device qualifies on its own.** At startup, every device view from the `vulkan`, `sycl`, and `hip` backends goes through an isolated probe. It checks that memory allocations are accounted for correctly and that results match a CPU reference. FDC places layers on a device only after it passes. On mixed-generation or multi-tile GPUs, each view is tested separately, so compatible cards contribute and unsupported ones stay out.

**Measured performance picks the backend.** When several qualified backends cover the same card, FDC keeps them as alternatives and chooses by measured performance.

To see the GPUs and drivers FDC detected, the architecture matches, the installed bundles, and the status of each probe, run:

```sh
fdc doctor --backends
```
