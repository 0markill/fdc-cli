---
title: Quickstart
description: Serve a model on this machine, connect Codex or Claude Code, and add a second machine.
---

You need macOS on Apple Silicon or Linux on `x86_64`, and an instruction-tuned GGUF model. A 7B or 8B model at Q4_K_M is a good first choice. On Windows, start with [installation](/fdc-cli/getting-started/installation/).

## 1. Install

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
fdc host preview --compare
```

If the installer prints a directory to add to your `PATH`, add it before you run the second command.

## 2. Serve a model

The file name becomes the model name, so this one is called `my-model`.

```sh
fdc create --model /path/to/my-model.gguf
```

Leave it running. In a second terminal, wait until your model shows a ready group:

```sh
fdc status
```

## 3. Connect your coding tool

Start Codex:

```sh
fdc run codex -- codex --model my-model
```

Or Claude Code:

```sh
fdc run claude-code -- claude --model my-model
```

The connection lasts for that session, and your own OpenAI or Anthropic settings stay as they are. For other tools, see [integrations](/fdc-cli/integrations/).

To check the whole path, including tool calls:

```sh
fdc doctor --live --integration codex --model my-model
```

```text
Streaming tool call received
```

If you see anything else, go to [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/).

## 4. Add a second machine

Step 2 listens on this machine only. Stop it with Ctrl+C, [give control an address on your network](/fdc-cli/networking-and-scale/networks-and-join-keys/#create-a-cell), and start it from that config:

```sh
fdc create --config ./config/host.toml
```

Create a single-use key:

```sh
fdc invite create --ttl 3600 --max-uses 1 --role worker
```

Save the key as `join-key.txt` on the second machine. Install FDC there as in step 1, then join:

```sh
fdc join --key-file ./join-key.txt --role worker
```

FDC writes the worker's config for you. Open `~/.fdc/hosts/default/worker.toml` and [set an address your other machines can reach](/fdc-cli/networking-and-scale/networks-and-join-keys/#start-a-worker-after-it-joins), then start the worker:

```sh
fdc host start --config ~/.fdc/hosts/default/host.toml
```

Back on the first machine, check that the worker is connected:

```sh
fdc devices list
fdc status
```

Once your apps are sending requests, run `fdc advise`. It measures your cluster and [tells you what to change](/fdc-cli/models/execution-and-tuning/#ask-fdc-what-to-change).

## Next

- [Add cloud spot instances](/fdc-cli/deployment/spot-and-elastic-scaling/)
- [Speed it up](/fdc-cli/models/execution-and-tuning/)
- [See what more memory buys you](/fdc-cli/interactive-simulator/)
