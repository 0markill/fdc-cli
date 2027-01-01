---
title: Hosts and hardware
description: See what hardware can run your models, start workers, and set resource limits.
---

FDC runs models on a CPU and speeds up with each layer that fits in GPU memory (VRAM).

## Start and check a host

See how many logical processors this machine has. `--compare` adds a reminder that comparing backends takes measurements from connected workers.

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

Workers discover the CPU and supported accelerators in your build, including Apple Metal and NVIDIA CUDA when available. FDC spreads work across devices and machines based on the memory and speed each one reports and how fast the links between them are. Devices that share unified memory draw from the same pool.

If a model is bigger than available RAM, FDC [streams the remaining layers from SSD](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory). Leave room for the disk cache, data moving into memory, and the model's work on each request.

To cap a worker's memory or disk use, set `[resources].max_memory_bytes` and `[resources].max_storage_bytes` in its config, then restart that role. The host runner's role-specific `memory_bytes` sets a separate limit for the worker or control process. `fdc host preview` doesn't read these caps. Workers, the host runner, and the OS still enforce them.

To change the limits of a running host, or to drain and stop it, run these on the host itself as the user that started it:

```sh
fdc host limits --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
fdc host stop
```

Both act on the host that `fdc create --model` set up in your active context. For a host started from your own file, add `--config ./config/host.toml`.
