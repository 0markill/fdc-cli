---
title: What's new in v0.4.0
description: Unified CLI, client integrations, optional networking services and adapter workflows.
---

FDC v0.4.0 brings model setup, client sessions, and updates together in one CLI. Start with a local model, then add more workers or connect clusters as your setup grows.

## Run a model from your coding tool

You can set up a host, deploy a model under a name you choose, and launch your client from `fdc`. The release includes eight integrations across coding tools such as Codex CLI and Claude Code, Antigravity, MCP over standard input and output, and the OpenAI and Anthropic Python SDKs. For a supported client, FDC can set up the connection just for that session. [Explore integrations](/fdc-cli/integrations/)

Start on a CPU or use Apple Metal or NVIDIA CUDA when available. FDC uses what your workers report about their hardware and available space to decide where a model can run. When a model is bigger than memory, workers stream the remaining layers from SSD, and disk read speed sets the pace of those layers. Each layer that fits in memory, and especially GPU memory (VRAM), makes every token faster. [See what your hardware can run](/fdc-cli/networking-and-scale/hosts-and-hardware/)

## Connect your devices

A self-hosted relay gives devices a way to connect when a firewall blocks a direct connection. Run the relay yourself to help new devices join and pass requests between connected devices. [Set up a relay](/fdc-cli/networking-and-scale/self-hosted-relay/)

A gateway gives clients an address to send requests to. FDC starts a local gateway for supported client sessions. You can also run a standalone gateway to serve multiple clusters from one URL. It passes short-lived, single-request tokens to the selected destination. [Connect clusters through a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/)

## Reuse a base model for different tasks

An adapter adds a specialty to a model, such as writing tests or reviewing a patch. You can keep an adapter cached on disk, load it into memory when needed, and free that memory when it’s idle. Turn on `alora_effective_prefix_reuse` with `exact_prefix_reuse`, set a block size, and switching between compatible aLoRA adapters keeps the shared start of a prompt warm. [Use and cache adapters](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/)

The optional Python Adapter Toolkit works offline. Use it to convert supported checkpoints to GGUF, make adapters smaller, merge compatible adapters, or evaluate a transfer to another base model. [Explore the Adapter Toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/)

## Check an update before you install

Run `fdc update --check` to see your installed version and the latest signed release. Run `fdc update --dry-run` to list what would be installed. Both verify the publisher’s signature before reporting what’s available. [Find downloads and update instructions](/fdc-cli/releases/downloads/)

Start with the [Quickstart](/fdc-cli/getting-started/quickstart/), add cheap capacity with [Spot Instances & Elastic Scaling](/fdc-cli/deployment/spot-and-elastic-scaling/), or look up a command in the [CLI reference](/fdc-cli/reference/cli/).

[View the v0.4.0 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.0).
