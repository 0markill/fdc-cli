---
title: Hosts and hardware
description: See what hardware can run your models, start workers, and set resource limits.
---

FDC can run models on a CPU and use GPU memory (VRAM) to speed things up when available. Use this guide to check which workers are connected and set limits for the machines they run on.

## Start and check a host

Start with a local hardware preview. It shows how many logical processors this machine has. With `--compare`, it also notes that comparing backends requires measurements from connected workers.

```sh
fdc host preview --compare
```

Start the services you set up in your host config. The host runner stays in the foreground, so open a second terminal to list workers in your current context.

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

Workers discover the CPU and supported accelerators in your build, including Apple Metal and NVIDIA CUDA when available. FDC can spread work across devices and machines based on what each can handle and how fast they can communicate. Devices that share unified memory draw from the same pool.

If a model is bigger than available RAM, check whether it can [stream weights from SSD](/fdc-cli/models/execution-and-tuning/). Leave room for the disk cache, data moving into memory, and the model's work on each request.

To cap a worker's memory or disk use, set `[resources].max_memory_bytes` and `[resources].max_storage_bytes` in its config, then restart that role. The host runner's role-specific `memory_bytes` sets a separate limit for the worker or control process. The CLI preview assumes you haven't set a cap—workers, the host runner, and the OS still enforce their budgets.

:::note
Changing limits and stopping a host directly from the CLI are coming in a future release. These are the CLI forms for those operations.
:::

```sh
fdc host limits --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
fdc host stop
```
