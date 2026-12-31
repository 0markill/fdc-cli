---
title: Hosts and hardware
description: Inspect worker capacity, start and drain roles, and understand resource admission.
---

```sh
fdc host preview --compare
fdc host start --config ./config/host.toml
fdc host status
fdc host drain WORKER_ID --deadline-millis 30000
```

`preview --compare` reports available logical CPU count and says measured worker reports are required for backend comparison. `start` runs the managed supervisor in the foreground. `status` queries workers in the selected context. Drain applies a grace period to the selected worker. When managed by systemd, launchd or the Windows Service Control Manager, stop the service through that manager after draining.

## Placement and limits

Worker discovery follows the installed ggml registry. CPU, Metal, CUDA and other supported backends contribute when discovered and permitted. Merit-based placement takes account of available resources, work shape and measured service or link characteristics. Multi-GPU and unified-memory devices are subject to physical pool identity and live budget validation. Several logical devices can share one physical pool.

Default CLI host policy requests no operator cap. The worker, supervisor, OS and execution path still enforce budgets. The sample managed host and worker TOML files include explicit example ceilings.

```sh
fdc host limits --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
fdc host stop
```

These parsed verbs currently return `host management endpoint required`. To set a persistent worker ceiling, use `[resources].max_memory_bytes` and `[resources].max_storage_bytes` in the worker configuration and restart the managed role. The supervisor’s role-specific `memory_bytes` settings define separate process budgets.

Check whether the selected deployment can use [bounded SSD streaming](/fdc-cli/models/execution-and-tuning/) when its artifact exceeds available RAM. Include cache space, staging memory, KV and workload limits in that assessment.
