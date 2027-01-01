---
title: Overview
description: Run inference using the compute, memory, storage and network available to your fleet.
---

FDC lets you run AI models on computers you already have. Start on one computer, then add workers to share the work across your network.

## Use the hardware you have

A CPU and system RAM are enough to start. FDC also uses Apple Metal and unified memory, NVIDIA CUDA and GPU memory, or other backends your worker supports. The more of a model that sits in GPU memory (VRAM), the faster it replies.

When a model is bigger than memory, FDC streams the remaining layers from SSD, and disk read speed sets the pace of those layers. Leave enough memory for the math, the data coming off disk, and the conversation context the model is using.

## Pick a setup

| If you want to… | Start here |
| --- | --- |
| Run a model on your own computer | Start the control service and worker together. One takes requests and the other runs the model. [Follow the quickstart](/fdc-cli/getting-started/quickstart/) |
| Share work across your local network | Connect authorized workers to the control service on a network where they can reach one another. [Learn about networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/) |
| Connect devices or clusters across the internet | Run a [relay](/fdc-cli/networking-and-scale/self-hosted-relay/) when devices can’t connect directly. Use a [gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) to give clients one address for multiple clusters. |

Start with a small model. When you find one in a catalog, deploy it so your workers know which file to load. Wait until a worker group reports that it’s ready before sending a prompt. Once it replies, move up to a larger model, longer prompts, or more requests at a time. Memory sets how far you go before layers start streaming from disk.
