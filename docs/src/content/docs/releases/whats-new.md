---
title: What's new in v0.4.3
description: An MCP server with a status App, a live cluster summary, faster disk streaming, tuning advice, text to speech, and a new NVIDIA driver minimum on Linux.
---

FDC v0.4.3 lets your coding agent look up models and check your cluster, speeds up reading big models from disk, and suggests settings that fit your traffic. It can also turn text into speech.

:::caution[Before you update]
- **Update every host together.** v0.4.3 uses a new wire protocol, so control and workers on older versions can't connect to it.
- **Plan to deploy your models again.** v0.4.3 can't read the worker group records an older version saved. [Undeploy your models](/fdc-cli/models/deploying-models/#drain-and-remove) before you update, then deploy them afterwards.
- **Check your NVIDIA driver on Linux.** The `cuda12` bundle needs version `550.54.14` or later. Run `nvidia-smi` to see yours.
- **MCP clients that submit jobs:** `fdc run mcp-stdio` is now read-only. Change the arguments to `["mcp", "stdio", "--allow-operator-tools"]` to keep `submit_job`.
- **Saved Codex profiles:** FDC now saves to `fdc.config.toml` instead of editing `config.toml`. Run `fdc integrations rollback codex` after you update, then [save the profile again](/fdc-cli/integrations/codex/#save-it-permanently-optional).
:::

## Work with FDC from your agent

- **Look up models from any MCP client.** `fdc run mcp-stdio` lists your models and routes and checks whether a model fits. Use `fdc mcp stdio --allow-operator-tools` for cluster status, tuning advice, and background jobs. [Set up the MCP server](/fdc-cli/integrations/mcp-stdio/)
- **See your cluster in the chat.** In clients that support MCP Apps, the status App shows an overview, deployments, workers, and diagnostics. It only reads. [Open the status App](/fdc-cli/integrations/mcp-stdio/#watch-your-cluster-in-the-status-app)
- **Approve the exact job.** Each approval covers one submit or cancel, works once, and expires after two minutes. [Approve each job](/fdc-cli/integrations/mcp-stdio/#approve-each-job)
- **Follow jobs as MCP tasks.** Clients that support MCP `2026-07-28` can track a deadline job as a task and collect its result. [Follow jobs as tasks](/fdc-cli/integrations/mcp-stdio/#follow-jobs-as-mcp-tasks)
- **Serve MCP over HTTP.** `fdc mcp serve` listens on loopback by default and needs a token that's tied to your client certificate. Any other address needs TLS. [Serve MCP over HTTP](/fdc-cli/integrations/mcp-stdio/#serve-mcp-over-http)
- **Add native bundles.** There are bundles for Claude Code, Codex, DeepSeek Harness, OpenCode, and Antigravity. They aren't in the release archives, so you build them from the engine source, and the marketplace catalog isn't signed yet. [See what's been tested](/fdc-cli/integrations/#find-an-integration)
- **Use DeepSeek tools.** FDC can start [DeepSeek Harness](/fdc-cli/integrations/deepseek-harness/) (`dsh`). For [DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/), it now selects the `openai` provider and checks that you have version `0.8.35`.

## Watch your cluster in a terminal

`fdc status --watch` keeps the cluster summary on screen while you add a machine or wait for a model to load. Add `--json` to send each snapshot to a script. [See every flag](/fdc-cli/reference/cli/#fdc-status)

## Read big models from disk faster

Four worker enhancements speed up [SSD streaming](/fdc-cli/models/execution-and-tuning/#run-a-model-bigger-than-memory), which runs models larger than RAM or VRAM.

- **Verified reads that overlap compute.** `parallel_verified_streaming` checks each block's SHA-256 digest as soon as it's read, while the next block loads and the model computes.
- **Native batched reads.** `batched_direct_storage_io` uses `MTLIOCommandQueue` on macOS 13 or later, `io_uring` on Linux, and overlapped unbuffered `ReadFile` on Windows. It needs `uncached_direct_weight_io`.
- **Shared reads planned once.** `verified_sweep_scheduling` reuses blocks that are still in memory, and counts the cost of loading a block again before evicting it.
- **Paired reads from the original file.** `selective_streaming_layouts` reads neighboring blocks together, with no second copy of the model on disk.

All four are permitted by default, and streaming itself stays opt-in. Each streaming stage times them on its own file and uses only the ones that are faster. A stage that fits in memory pays nothing. No end-to-end FDC speedup has been measured yet. [See how they work and how to turn them off](/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration)

## Tune your cluster with less editing

- **Get advice that fits your traffic.** `fdc advise` suggests changes and shows what it measured. It can apply live policy changes after a dry run. [Ask FDC what to change](/fdc-cli/models/execution-and-tuning/#ask-fdc-what-to-change)
- **Change one feature at a time.** `performance_enhancements_add` and `performance_enhancements_remove` keep the rest of the defaults, so you don't have to copy the whole list. [Performance settings](/fdc-cli/reference/configuration/#performance)
- **Share work as soon as a second machine joins.** A host made with `fdc create --model` sends requests to machines you add with `fdc join`, with no policy edits. [See what create sets up](/fdc-cli/reference/cli/#fdc-create)
- **Try a setting on live traffic, with a limit.** In `bounded_trials` mode, control compares a change with your current setting and stops at the loss you allow. It's off by default. [Let control run bounded trials](/fdc-cli/reference/configuration/#let-control-run-bounded-trials)

## Turn text into speech

Deploy a text-to-speech model and send text to `POST /v1/audio/speech`. You get WAV or raw PCM back, all at once or as it's generated. If one worker can't hold the whole model, the vocoder can run on another. [Serve a speech model](/fdc-cli/models/deploying-models/#turn-text-into-speech)

## Smaller GPU kernels on Linux

The Linux `cuda12` bundles now compress their GPU kernels with LZ4, which keeps support for eight GPU architectures within the size a Linux library can link. That's why they need the newer driver. FDC doesn't check the driver version for you. [Check what your GPU needs](/fdc-cli/getting-started/installation/#gpu-drivers-and-backend-bundles)

v0.4.3 has the same five targets and backend bundles as v0.4.2. Every archive has a SHA-256 checksum and is listed in a signed manifest. Runtime tests on physical GPUs are still open for `cuda12` and `vulkan`.

[View the v0.4.3 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.3), or [download it](/fdc-cli/releases/downloads/).

## Also in v0.4.2

FDC v0.4.2 added Linux ARM64, separate GPU bundles for Windows and Linux, decision models, and gateway routing across your own clusters.

### All 5 targets and detached GPU bundles

Every release download is verified and Ed25519-signed offline, and every archive stays under 2 GiB with no split parts:

- **macOS Apple Silicon** (`aarch64-apple-darwin`): host package + `metal` and `blas` bundles
- **macOS Intel** (`x86_64-apple-darwin`): host package with 13 CPU SIMD modules
- **Windows x86-64** (`x86_64-pc-windows-msvc`): host package + `vulkan` and `cuda12` bundles
- **Linux ARM64** (`aarch64-unknown-linux-gnu`): host package + `vulkan` and `cuda12` bundles
- **Linux x86-64** (`x86_64-unknown-linux-gnu`): host package + `vulkan` and `cuda12` bundles

All three `cuda12` bundles include 174 `ggml-cuda` kernels compiled for `sm_61` through `sm_120a`, plus bundled CUDA 12.8.1 runtime libraries (`libcudart`, `libcublas`, `libcublasLt`) and NVIDIA license notices. Your host's NVIDIA driver (`nvcuda.dll` / `libcuda.so.1`) and Vulkan loader (`vulkan-1.dll` / `libvulkan.so.1`) stay host prerequisites and aren't bundled.

All archives passed architecture, export, linkage-closure, checksum, and signature verification.

### Decision models, routing, and prompt features

These use a different wire protocol from v0.4.1, so the two versions don't connect to each other.

- **Gateway routing across clusters.** Route requests to your own clusters with `fdc run --gateway` and issue scoped gateway tokens with `fdc gateway delegate`. [Connect clusters through a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/)
- **Decision models.** Deploy a System One model and ask it to choose, score, or judge text through `POST /v1/systemone`. Every answer comes with probabilities. [Serve a decision model](/fdc-cli/models/deploying-models/#serve-a-decision-model)
- **Decision models for routing.** Point a gateway route at a decision model on your own cluster with an `fdc://` address. It sees only the hints you allow, uses the caller's own permissions, and can say it doesn't know. [Host the decision model](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster)
- **Stricter private routing.** A private request now skips every decision provider except an `fdc://` one or one on a loopback IP address. `local_decision_provider_id` has to name one of those too, or the gateway refuses the config. [Provider settings](/fdc-cli/reference/configuration/#gateway)
- **New prompt blocks saved to disk.** `kv_creation_tier_placement` writes a block to the SSD when it's made instead of waiting for it to be reused. [Save new prompt blocks](/fdc-cli/models/execution-and-tuning/#save-new-prompt-blocks-to-disk-right-away)
- **Drafting on long prompts.** `bounded_draft_kv` keeps a small draft model working after the prompt outgrows its context. [Draft on long prompts](/fdc-cli/models/execution-and-tuning/#draft-on-prompts-longer-than-the-draft-models-context)
- **Branched EAGLE-3.** `branched_eagle3` guesses several next tokens at once and checks them in one pass. [Try several next tokens](/fdc-cli/models/execution-and-tuning/#try-several-next-tokens-with-eagle-3)

The last three stay off until you name them in `worker.toml`.

[View the v0.4.2 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.2).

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
