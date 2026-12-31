---
title: Execution and tuning
description: Learn how FDC runs models across devices and what to measure on your hardware.
---

FDC can use CPU, RAM, GPUs, and SSDs to run a model across one or more machines. Use this guide to understand the available ways to run a model and see what changes for your workload.

## Share work across machines

- **Split a model across devices.** Give each worker a section of a large model. Each worker passes its results to the next one. If replies pause between tokens, check the network links between workers.
- **Read the prompt and stream the reply on different machines.** One worker or group reads the prompt, then hands its work to another group that generates the reply. For long prompts, check how long requests wait for the first group and how long the handoff takes.
- **Share a long prompt across workers.** With ring context parallelism, workers handle different parts of the prompt and share the information they need to read it together. Check which workers are in the group and whether the model and prompt shape are supported.

## Run a model that needs more memory

**Stream weights from SSD.** When a compatible model is bigger than available RAM, workers can read some model weights from disk as needed. You still need memory for the data being read, the prompt and reply state, and the work the model is doing. A placement preview can report `Resident` when the model fits in memory, `SsdStreamed` when it can run from SSD, or `CannotFit` when the available resources are too small. When streaming, check SSD activity and how long the first load takes.

**Load experts as needed.** Some models use different parts of the model for different tokens. On compatible mixture-of-experts models, FDC can load those parts as needed and reuse cached weights. Check how often workers have to read expert weights from storage.

## Draft and verify replies

Speculative decoding asks a draft model or draft path to suggest the next few tokens. The main model checks the suggestions and keeps the tokens it accepts. If you try it, check how many suggestions the main model accepts and whether the full setup serves more output with the resources you have.

## Experiment with configuration

Start with the default settings and send requests like the ones you expect to serve. Measure how long it takes to see the first token, the gaps between tokens, and the time to finish. Check how much total work the setup completes, too. If you try a preview feature, repeat the same workload and check output and resource use before rolling it out.

Set named preview features with `performance_enhancements` at the top level of your config. The [performance config reference](/fdc-cli/reference/configuration/#performance) shows where to opt in, and the [observability guide](/fdc-cli/workloads-and-security/diagnostics-and-observability/) shows where to check measurements.

The worker and control `[network]` tables also let you tune how traffic moves between machines. You can choose a congestion controller with `congestion_controller` (`cubic`, `new_reno`, or `bbr`). Set a starting send window with `initial_congestion_window_bytes` or an initial round-trip estimate with `initial_rtt_micros`. The `segmentation_offload` setting controls whether the transport hands off packet splitting. A custom starting window needs an explicit controller. Omit these settings to keep the transport defaults.
