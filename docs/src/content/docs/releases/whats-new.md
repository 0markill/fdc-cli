---
title: What's new in v0.4.2
description: All 5 targets including Linux ARM64, detached CUDA 12 and Vulkan bundles, System One decision models, hosted gateway routing, and new opt-in speedups.
---

FDC v0.4.2 ships all five targets together — including Linux ARM64 and detached `cuda12` and `vulkan` bundles for Windows and Linux — along with System One decision models, hosted gateway routing, and new opt-in prompt and drafting features.

## Landed after v0.4.2: disk-streaming acceleration

Four worker enhancements for models larger than RAM or VRAM are now in the engine. The v0.4.2 downloads don't include them, so don't add their names to a v0.4.2 config.

- **Verified reads that overlap compute.** `parallel_verified_streaming` checks each block's SHA-256 digest as soon as it's read, while the next block loads and the model computes.
- **Native batched reads.** `batched_direct_storage_io` uses `MTLIOCommandQueue` on macOS 13 or later, `io_uring` on Linux, and overlapped unbuffered `ReadFile` on Windows. It needs `uncached_direct_weight_io`.
- **Shared reads planned once.** `verified_sweep_scheduling` reuses blocks that are still in memory, and counts the cost of loading a block again before evicting it.
- **Paired reads from the original file.** `selective_streaming_layouts` reads neighboring blocks together, with no second copy of the model on disk.

All four are permitted by default, and streaming itself stays opt-in. Each streaming stage times them on its own file and uses only the ones that are faster. A stage that fits in memory pays nothing. No end-to-end FDC speedup has been measured yet. [See how they work and how to turn them off](/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration)

## All 5 targets and detached GPU bundles

Every release download is verified and Ed25519-signed offline, and every archive stays under 2 GiB with no split parts:

- **macOS Apple Silicon** (`aarch64-apple-darwin`): host package + `metal` and `blas` bundles
- **macOS Intel** (`x86_64-apple-darwin`): host package with 13 CPU SIMD modules
- **Windows x86-64** (`x86_64-pc-windows-msvc`): host package + `vulkan` and `cuda12` bundles
- **Linux ARM64** (`aarch64-unknown-linux-gnu`): host package + `vulkan` and `cuda12` bundles
- **Linux x86-64** (`x86_64-unknown-linux-gnu`): host package + `vulkan` and `cuda12` bundles

All three `cuda12` bundles include 174 `ggml-cuda` kernels compiled uncompressed for `sm_61` through `sm_120a`, plus bundled CUDA 12.8.1 runtime libraries (`libcudart`, `libcublas`, `libcublasLt`) and NVIDIA license notices. Your host's NVIDIA driver (`nvcuda.dll` / `libcuda.so.1`) and Vulkan loader (`vulkan-1.dll` / `libvulkan.so.1`) stay host prerequisites and aren't bundled.

All archives passed architecture, export, linkage-closure, checksum, and signature verification. Physical GPU runtime qualification (`cuda12` on Windows/Linux and `vulkan`) runs separately from the build and remains open pending physical GPU test hosts.

## Included in v0.4.2

These use a new wire protocol version relative to v0.4.1, so update control and workers together.

- **Gateway routing across clusters.** Route requests to your own clusters with `fdc run --gateway` and issue scoped gateway tokens with `fdc gateway delegate`. [Connect clusters through a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/)
- **Decision models.** Deploy a System One model and ask it to choose, score, or judge text through `POST /v1/systemone`. Every answer comes with probabilities. [Serve a decision model](/fdc-cli/models/deploying-models/#serve-a-decision-model)
- **Decision models for routing.** Point a gateway route at a decision model on your own cluster with an `fdc://` address. It sees only the hints you allow, uses the caller's own permissions, and can say it doesn't know. [Host the decision model](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster)
- **Stricter private routing.** A private request now skips every decision provider except an `fdc://` one or one on a loopback IP address. `local_decision_provider_id` has to name one of those too, or the gateway refuses the config. [Provider settings](/fdc-cli/reference/configuration/#gateway)
- **Easier performance toggles.** Use `performance_enhancements_add` and `performance_enhancements_remove` to change individual features without rewriting the full default list. Check cluster-specific suggestions with `fdc advise`. [Execution and tuning](/fdc-cli/models/execution-and-tuning/)
- **New prompt blocks saved to disk.** `kv_creation_tier_placement` writes a block to the SSD when it's made instead of waiting for it to be reused. [Save new prompt blocks](/fdc-cli/models/execution-and-tuning/#save-new-prompt-blocks-to-disk-right-away)
- **Drafting on long prompts.** `bounded_draft_kv` keeps a small draft model working after the prompt outgrows its context. [Draft on long prompts](/fdc-cli/models/execution-and-tuning/#draft-on-prompts-longer-than-the-draft-models-context)
- **Branched EAGLE-3.** `branched_eagle3` guesses several next tokens at once and checks them in one pass. [Try several next tokens](/fdc-cli/models/execution-and-tuning/#try-several-next-tokens-with-eagle-3)

The last three stay off until you name them in `worker.toml`.

[View the v0.4.2 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.2), or [download it](/fdc-cli/releases/downloads/).

## Unreleased on `0markill/fdc` `main` (`d0d60c42`)

These changes are in the engine and ship in the next tagged CLI release. v0.4.2 is still the latest download. Its 40 assets are signed with Ed25519, and none of them include the changes in this section.

- **Look up models from any MCP client.** `fdc run mcp-stdio` now lists your models and routes and checks whether a model fits. Add `--allow-operator-tools` to `fdc mcp stdio` for cluster status, tuning advice, and background jobs. [Set up the MCP server](/fdc-cli/integrations/mcp-stdio/)
- **Serve MCP over HTTP.** `fdc mcp serve` listens on loopback by default and needs a token that's tied to your client certificate. Any other address needs TLS. [Serve MCP over HTTP](/fdc-cli/integrations/mcp-stdio/#serve-mcp-over-http)
- **Approve the exact job.** Each approval covers one submit or cancel, works once, and expires after two minutes. [Approve each job](/fdc-cli/integrations/mcp-stdio/#approve-each-job)
- **Follow jobs as MCP tasks.** Clients that support MCP `2026-07-28` can track a deadline job as a task and collect its result. [Follow jobs as tasks](/fdc-cli/integrations/mcp-stdio/#follow-jobs-as-mcp-tasks)
- **Native bundles.** Claude Code and Codex can install FDC as a plugin from a local marketplace folder. There are also bundles for DeepSeek Harness, OpenCode, and Antigravity, and examples for the OpenAI and Anthropic SDKs. [See what's been tested](/fdc-cli/integrations/#find-an-integration)
- **DeepSeek Harness.** Use your FDC models in `dsh`. Its FDC tools don't load yet because of a bug in the MCP server's tool list. [Set up DeepSeek Harness](/fdc-cli/integrations/deepseek-harness/)
- **DeepSeek TUI setup.** FDC selects the `openai` provider for you and checks that you have version `0.8.35`. [Use DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/)

The marketplace catalog and its index files aren't signed yet. Release downloads still are.

:::caution[Before you update]
- **MCP clients that submit jobs:** `fdc run mcp-stdio` becomes read-only. Change the arguments to `["mcp", "stdio", "--allow-operator-tools"]` to keep `submit_job`.
- **Saved Codex profiles:** FDC now saves to `fdc.config.toml` instead of editing `config.toml`. Run `fdc integrations rollback codex` after you update, then [save the profile again](/fdc-cli/integrations/codex/#save-it-permanently-optional).
:::

## Also in v0.4.1

FDC v0.4.1 gave you more control over adapters: load them before traffic arrives, call a set by name, and keep your cluster in step with a manifest.

:::caution[Updating a v0.4.0 cluster]
A v0.4.1+ cluster can't read v0.4.0 cluster records, and the two versions don't connect to each other. Update every host together and plan to start with an empty cluster store: deploy your models, register your adapters, and have your devices join again. Saved sessions and background jobs don't carry over, so collect any job results you need first.
:::

- **Warm an adapter before you need it.** Run `fdc adapter warm` to load an adapter before the first request needs it, or `--to-disk` to save a verified copy on disk. [Warm an adapter](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#warm-an-adapter-before-you-need-it)
- **Call an adapter set by name.** Activate a set with `--as code-reviewer`, and clients can ask for `code-reviewer` like any other model. [Name an adapter set](/fdc-cli/adapters-and-routing/mixture-of-loras/#give-the-set-a-model-name)
- **Remove old adapters with one sync.** Run `fdc adapter sync --prune` to register what's missing and remove drained adapters dropped from your manifest. [Sync a manifest](/fdc-cli/adapters-and-routing/adapter-lifecycle/#bulk-sync)

[View the v0.4.1 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.1).

## Also in v0.4.0

v0.4.0 brought model setup, client sessions, and updates together in one CLI. Start with a local model, then add more workers or connect clusters as your setup grows.

### Run a model from your coding tool

You can set up a host, deploy a model under a name you choose, and launch your client from `fdc`. The release includes eight integrations across coding tools such as Codex CLI and Claude Code, Antigravity, MCP over standard input and output, and the OpenAI and Anthropic Python SDKs. For a supported client, FDC can set up the connection just for that session. [Explore integrations](/fdc-cli/integrations/)

Start on a CPU or use Apple Metal or NVIDIA CUDA when available. FDC uses what your workers report about their hardware and available space to decide where a model can run. When a model is too big for one machine, FDC splits its layers across several. For Llama and Qwen3.5 models that still don't fit, you can turn on SSD streaming, which reads the layers from disk for every token. [See what your hardware can run](/fdc-cli/networking-and-scale/hosts-and-hardware/)

### Connect your devices

A self-hosted relay gives devices a way to connect when a firewall blocks a direct connection. Run the relay yourself to help new devices join and pass requests between connected devices. [Set up a relay](/fdc-cli/networking-and-scale/self-hosted-relay/)

A gateway gives clients an address to send requests to. FDC starts a local gateway for supported client sessions. You can also run a standalone gateway to serve multiple clusters from one URL. It passes short-lived, single-request tokens to the selected destination. [Connect clusters through a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/)

### Reuse a base model for different tasks

An adapter adds a specialty to a model, such as writing tests or reviewing a patch. You can keep an adapter cached on disk, load it into memory when needed, and free that memory when it's idle. Turn on `alora_effective_prefix_reuse` with `exact_prefix_reuse`, set a block size, and switching between compatible aLoRA adapters keeps the shared start of a prompt warm. [Use and cache adapters](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/)

The optional Python Adapter Toolkit works offline. Use it to convert supported checkpoints to GGUF, make adapters smaller, merge compatible adapters, or evaluate a transfer to another base model. [Explore the Adapter Toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/)

### Check an update before you install

Run `fdc update --check` to see your installed version and the latest signed release. Run `fdc update --dry-run` to list what would be installed. Both verify the publisher's signature before reporting what's available. [Find downloads and update instructions](/fdc-cli/releases/downloads/)

Start with the [Quickstart](/fdc-cli/getting-started/quickstart/), add cheap capacity with [Spot Instances & Elastic Scaling](/fdc-cli/deployment/spot-and-elastic-scaling/), or look up a command in the [CLI reference](/fdc-cli/reference/cli/).

[View the v0.4.0 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.0).
