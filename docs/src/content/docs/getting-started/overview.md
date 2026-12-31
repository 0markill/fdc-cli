---
title: Overview
description: Run inference using the compute, memory, storage and network available to your fleet.
---

FDC lets you run AI models on computers you already have. Start on one computer, then add workers to share the work across your network.

## Use the hardware you have

You can start with a CPU and system RAM. FDC can also use Apple Metal and unified memory, NVIDIA CUDA and GPU memory, or other backends supported by your worker. GPU memory (VRAM) can speed up a model.

With a compatible model and worker, FDC can read parts of the model from an SSD as it needs them. Leave enough memory for the math, the data coming off disk, and the conversation context the model is using.

## Pick a setup

| If you want to… | Start here |
| --- | --- |
| Run a model on your own computer | Start the control service and worker together. One takes requests and the other runs the model. [Follow the quickstart](/fdc-cli/getting-started/quickstart/) |
| Share work across your local network | Connect authorized workers to the control service on a network where they can reach one another. [Learn about networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/) |
| Connect devices or clusters across the internet | Run a [relay](/fdc-cli/networking-and-scale/self-hosted-relay/) when devices can’t connect directly. Use a [gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) to give clients one address for multiple clusters. |

Try a small model first. When you find one in a catalog, deploy it so your workers know which file to load. Wait until a worker group reports that it’s ready before sending a prompt. Once it works, you can try a larger model, longer prompts, or more requests at a time.
