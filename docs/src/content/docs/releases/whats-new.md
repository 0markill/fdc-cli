---
title: What's new in v0.4.1
description: Warm adapters ahead of traffic, serve adapter sets under their own model name, and prune old adapters from a manifest.
---

FDC v0.4.1 gives you more control over adapters: load them before traffic arrives, call a set by name, and keep your cluster in step with a manifest.

:::caution[Updating a v0.4.0 cluster]
A v0.4.1 cluster can't read v0.4.0 cluster records, and the two versions don't connect to each other. Update every host together and plan to start with an empty cluster store: deploy your models, register your adapters, and have your devices join again. Saved sessions and background jobs don't carry over, so collect any job results you need first.
:::

## Warm an adapter before you need it

Run `fdc adapter warm` to load an adapter before the first request needs it. Add `--to-disk` to save a verified copy on a worker's disk and leave model memory free. [Warm an adapter](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#warm-an-adapter-before-you-need-it)

## Call an adapter set by name

Activate a set with `--as code-reviewer`, and clients can ask for `code-reviewer` like any other model. The name stays tied to the exact adapter files you activated, so a replacement never slips in behind it. [Name an adapter set](/fdc-cli/adapters-and-routing/mixture-of-loras/#give-the-set-a-model-name)

## Remove old adapters with one sync

Run `fdc adapter sync --prune` to register what's missing from your manifest and remove the drained adapters you've dropped from it. If one of them isn't drained yet, prune stops and tells you which. [Sync a manifest](/fdc-cli/adapters-and-routing/adapter-lifecycle/#bulk-sync)

[View the v0.4.1 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.1), or [download it](/fdc-cli/releases/downloads/).

## Also in v0.4

v0.4.0 brought model setup, client sessions, and updates together in one CLI. Start with a local model, then add more workers or connect clusters as your setup grows.

### Run a model from your coding tool

You can set up a host, deploy a model under a name you choose, and launch your client from `fdc`. The release includes eight integrations across coding tools such as Codex CLI and Claude Code, Antigravity, MCP over standard input and output, and the OpenAI and Anthropic Python SDKs. For a supported client, FDC can set up the connection just for that session. [Explore integrations](/fdc-cli/integrations/)

Start on a CPU or use Apple Metal or NVIDIA CUDA when available. FDC uses what your workers report about their hardware and available space to decide where a model can run. When a model is bigger than memory, workers stream the remaining layers from SSD, and disk read speed sets the pace of those layers. Each layer that fits in memory, and especially GPU memory (VRAM), makes every token faster. [See what your hardware can run](/fdc-cli/networking-and-scale/hosts-and-hardware/)

### Connect your devices

A self-hosted relay gives devices a way to connect when a firewall blocks a direct connection. Run the relay yourself to help new devices join and pass requests between connected devices. [Set up a relay](/fdc-cli/networking-and-scale/self-hosted-relay/)

A gateway gives clients an address to send requests to. FDC starts a local gateway for supported client sessions. You can also run a standalone gateway to serve multiple clusters from one URL. It passes short-lived, single-request tokens to the selected destination. [Connect clusters through a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/)

### Reuse a base model for different tasks

An adapter adds a specialty to a model, such as writing tests or reviewing a patch. You can keep an adapter cached on disk, load it into memory when needed, and free that memory when it’s idle. Turn on `alora_effective_prefix_reuse` with `exact_prefix_reuse`, set a block size, and switching between compatible aLoRA adapters keeps the shared start of a prompt warm. [Use and cache adapters](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/)

The optional Python Adapter Toolkit works offline. Use it to convert supported checkpoints to GGUF, make adapters smaller, merge compatible adapters, or evaluate a transfer to another base model. [Explore the Adapter Toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/)

### Check an update before you install

Run `fdc update --check` to see your installed version and the latest signed release. Run `fdc update --dry-run` to list what would be installed. Both verify the publisher’s signature before reporting what’s available. [Find downloads and update instructions](/fdc-cli/releases/downloads/)

Start with the [Quickstart](/fdc-cli/getting-started/quickstart/), add cheap capacity with [Spot Instances & Elastic Scaling](/fdc-cli/deployment/spot-and-elastic-scaling/), or look up a command in the [CLI reference](/fdc-cli/reference/cli/).

[View the v0.4.0 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.0).
