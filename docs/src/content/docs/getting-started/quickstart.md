---
title: Quickstart
description: Start a local FDC network, deploy a model, connect a second machine or spot node, and launch Codex or Claude Code.
---

Go from a fresh machine to a live distributed inference engine in four steps — with copy-only commands and zero edits to your existing coding-tool configs.

:::note[Release binaries note]
The full `create → invite → join → discover → run` flow landed on `0markill/fdc` (`9b27d5a7`). Check [Downloads](/fdc-cli/releases/downloads/) to confirm your prebuilt binary includes that release (or build from source while the next tagged archive is being published).
:::

## Prerequisites

- **OS:** macOS (Apple Silicon) or Linux (`x86_64` / `aarch64`); Windows instructions are on the [installation page](/fdc-cli/getting-started/installation/).
- **A model file:** Any instruction-tuned GGUF model (pick a small one first, such as 7B–8B Q4_K_M). RAM + CPU is enough; GPU VRAM or Apple unified memory makes it faster, and NVMe streaming handles oversized models.
- **A coding tool (optional):** Codex CLI, Claude Code, OpenCode, DeepSeek TUI, Antigravity, or any OpenAI/Anthropic SDK client.

## 1. Install FDC and check your hardware

Install the CLI and host companion binaries (control, worker, and managed `etcd` helper):

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
```

Add the printed install directory to your `PATH` if prompted, then inspect what FDC detects on this machine:

```sh
fdc host preview --compare
```

You should see your logical CPU count and (once a worker runs) measured device memory, backend capabilities, and storage headroom.

## 2. Create a local network and deploy a model

Start a managed local network — FDC provisions local TLS credentials, starts managed loopback `etcd`, launches control + worker, and saves your `default` context:

```sh
fdc create --model /path/to/your-model.gguf
```

If you prefer an explicit config file (for custom ports, LAN announce addresses, or multiple roles), pass `--config`:

```sh
fdc create --config ./config/host.toml
```

Check live cluster health and model readiness (including whether the model is `Resident`, `SSD Streamed`, or `Cannot Fit`):

```sh
fdc status
fdc discover
```

Wait until your model reports at least one ready group in `fdc status`. Use `fdc models` to inspect deployed models and `fdc host status` to check worker details.

## 3. Connect your coding tool (session-only settings)

See which integrations FDC discovered on your `PATH` (plugin categories are discovered dynamically):

```sh
fdc integrations detect
```

Launch Codex CLI or Claude Code routed to your FDC deployment. FDC runs a temporary local HTTPS loopback bridge and injects session-only environment variables — your existing OpenAI or Anthropic config stays untouched:

```sh
fdc run codex -- codex --model my-model
```

Or for Claude Code:

```sh
fdc run claude-code -- claude --model my-model
```

After exiting, verify streaming tool calling end to end:

```sh
fdc doctor --live --integration codex --model my-model
```

Expected output contains:

```text
Streaming tool call received
```

If your model name or API endpoint isn't ready yet, check [diagnostics and observability](/fdc-cli/workloads-and-security/diagnostics-and-observability/).

## 4. Add a second machine or cloud spot node

To pool a spare laptop, desktop GPU, or cloud spot instance into the same network, mint a time-limited join key on your control machine:

```sh
fdc invite create --ttl 3600 --role worker
```

Copy the printed join key to the second machine (keep it secret) and run:

```sh
fdc join --key-file ./join-key.txt --role worker
```

Back on your control machine, inspect connected devices (approve pending nodes if you passed `--approve-nodes` on the invite):

```sh
fdc devices list
fdc status
```

Once connected, FDC discovers the new machine's hardware automatically and pools its memory and compute into placement — no matched GPU requirement. For spot instances, NAT relays, and scaling across clouds, read the [Spot Instances & Elastic Scaling guide](/fdc-cli/deployment/spot-and-elastic-scaling/).
