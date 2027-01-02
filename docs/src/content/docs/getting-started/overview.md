---
title: Overview
description: Run inference using the compute, memory, storage and network available to your fleet.
---

FDC lets you run AI models on computers you already have. Start on one computer, then add workers to share the work across your network.

## Use the hardware you have

A CPU and system RAM are enough to start. FDC also uses Apple Metal and unified memory, NVIDIA CUDA and GPU memory, or other backends your worker supports. The more of a model that sits in GPU memory (VRAM), the faster it replies.

When a model is too big for one machine, FDC splits its layers across several. If it still doesn't fit, you can [turn on SSD streaming](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory), which reads the layers from disk for every token, so speed depends on your SSD's read speed. Leave some memory free for the conversation itself.

FDC checks everything it streams against a SHA-256 digest before using it. Engines newer than v0.4.2 can overlap that check with reading and compute, combine neighboring reads, and reuse data that's already in memory. Each part of the model tries these on its own file and keeps only what's faster there. [See how disk-streaming acceleration works](/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration).

## Follow a request

Control checks each request once and picks the workers. The workers then pass model data straight to each other, and the reply streams back as they write it.

```mermaid
flowchart LR
  accTitle: The path of a request through FDC
  accDescr: A client can ask an optional gateway for a route, then sends its request to control. Control admits it to a group of workers, which run the model and stream the reply.
  client[Your app or coding tool]
  gateway[Gateway<br/>optional]
  control[Control<br/>checks access, picks workers]
  subgraph group[Worker group]
    direction TB
    gpu[GPU worker]
    mac[Mac worker]
    cpu[CPU worker]
    gpu <--> mac
    mac <--> cpu
  end
  client -. asks for a route .-> gateway
  client -->|request| control
  control <-->|work and tokens| group
  control -->|streamed reply| client
  class gpu vram
```

[Architecture and internals](/fdc-cli/reference/architecture-and-internals/) shows each step in detail.

## Pick a setup

| If you want to… | Start here |
| --- | --- |
| Run a model on your own computer | Start the control service and worker together. One takes requests and the other runs the model. [Follow the quickstart](/fdc-cli/getting-started/quickstart/) |
| Share work across your local network | Connect authorized workers to the control service on a network where they can reach one another. [Learn about networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/) |
| Connect devices or clusters across the internet | Run a [relay](/fdc-cli/networking-and-scale/self-hosted-relay/) when devices can’t connect directly. Use a [gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) to give clients one address for multiple clusters. |

[Use cases](/fdc-cli/getting-started/use-cases/) walks through six setups, including home automation, a shared office, and an air-gapped financial desk.

Start with a small model. When you find one in a catalog, deploy it so your workers know which file to load. Wait until a worker group reports that it’s ready before sending a prompt. Once it replies, move up to a larger model, longer prompts, or more requests at a time. Your machines' combined memory limits how large a model you can run at full speed.
