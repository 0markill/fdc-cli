---
title: Execution and tuning
description: What each performance feature does, the exact setting that turns it on, and when it helps.
---

You don't have to tune anything to start. FDC splits a model across your machines by default, and `fdc create --model` turns on prompt reuse. Everything else on this page is opt-in. Each section says what the feature does, how to turn it on, and when it helps.

## Turn features on

`performance_enhancements` is a list of features. Put it at the top of `worker.toml` and `control.toml`, before any `[table]`, and restart the role to apply a change. If you started with `fdc create --model`, both files are in `~/.fdc/hosts/default/`, or the folder named after your context. Stop the command, edit them, and run it again.

| What you write | What you get |
| --- | --- |
| Nothing | The engine's defaults, limited to what your config supports |
| A list of names | Exactly those features |
| `[]` | Every feature off, for a clean baseline |

By default, FDC turns on prompt reuse once you set a block size, lossless compression of the data workers send each other, and other small speedups. [See every default](/fdc-cli/reference/configuration/#performance). The opt-in features below stay off until you name them.

Your list replaces the defaults, so include everything you want to keep. This worker config keeps prompt reuse and adds aLoRA reuse:

```toml
performance_enhancements = ["exact_prefix_reuse", "alora_effective_prefix_reuse"]

[process]
runtime_prefix_block_tokens = 64
```

If you already have a `[process]` table, add the line to it. A misspelled name stops the role from starting. See [performance settings](/fdc-cli/reference/configuration/#performance) for every name on this page and what it needs.

The [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) list every name, where it goes, and the settings it reads.

| Your problem | What to turn on | What decides the gain |
| --- | --- | --- |
| Replies stream too slowly | [Drafting](#draft-ahead-and-verify) | How many guesses are right, and how far away the drafter is |
| Long prompts hold up replies in progress | [Prefill and decode split](#split-prompt-reading-from-replies) | The speed of the link between the two groups |
| One prompt is too long for one worker to read quickly | [Ring context parallelism](#split-prompt-reading-from-replies) | The speed of the links between those workers |
| Repeat prompts go to a worker that hasn't seen them | [Cache-affine routing](#skip-repeated-prompt-work) | How much of each prompt repeats |
| The model doesn't fit in memory | [Another machine](#pool-layers-across-machines), or [SSD streaming](#run-a-model-bigger-than-memory) | Memory across your machines, or the speed of your SSD |

## Pool layers across machines

A model is a stack of layers that run in order. When it doesn't fit on one machine, FDC gives each worker a run of layers that fits in its memory. Each worker runs its layers and sends the result straight to the next one. GPUs, Macs, and CPU servers can hold different amounts of the same model.

This is on by default. To use it, [add a worker](/fdc-cli/networking-and-scale/networks-and-join-keys/#invite-and-enroll-a-device) and deploy a model. Each token crosses the network once for every boundary between machines, so keep workers that share a model on one LAN. In separate regions, run a full copy of the model in each.

## Run a model bigger than memory

By default, FDC only runs a model that fits in memory, on one worker or split across several. If it doesn't fit, you can add a machine or turn on SSD streaming.

**SSD streaming** keeps one or two layers in memory at a time and reads every layer from the SSD for each token. Add both names to the worker's list:

```toml
performance_enhancements = [
  "exact_prefix_reuse",
  "streaming_weight_residency",
  "uncached_direct_weight_io",
]
```

Without `uncached_direct_weight_io`, FDC sets aside enough memory to cache the whole file, so the model still has to fit. Streaming works with Llama and Qwen3.5 models. A worker that streams reads all of its layers from disk, so turn it on only where you need it.

The SSD sets the speed. A 42 GB model on a 7 GB/s drive takes at least 6 seconds per token.

Once a model is deployed, `fdc discover` shows its memory tier:

| Tier | What it means |
| --- | --- |
| `RESIDENT` | The model file fits in one worker's free memory. |
| `unknown` | It doesn't fit in one worker, or no worker has reported its memory yet. The model can still run split across workers, or from disk with SSD streaming on. |

To see whether the model is taking requests, [check its `readiness`](/fdc-cli/models/discovery-and-catalogs/#find-a-model).

**MoE offload** is for mixture-of-experts models, which use only a few of their parts, called experts, for each token. FDC caches the experts used most recently and reads the others from the SSD as tokens need them. Add `moe_expert_caching` to the worker's list. If the model is bigger than the machine's memory, add `uncached_direct_weight_io` too. Replies slow down when the topic changes often, because more experts have to be read.

## Skip repeated prompt work

**Exact prefix reuse** saves the work FDC did on the start of a prompt. When a later request starts with the same tokens, FDC loads that work and reads only what's new. Coding agents gain the most, because they send the same system prompt and files on every turn. Put the text that doesn't change first, since reuse stops at the first difference.

`fdc create --model` turns this on. In a `worker.toml` you write yourself, set the block size. FDC saves and reuses prompts in whole blocks of this many tokens:

```toml
[process]
runtime_prefix_block_tokens = 64
```

**Cache-affine routing** matters when you run several copies of a model. Each copy remembers only the prompts it has read, so related requests should go to the same one. Two things turn it on:

1. In `policy.toml`, set the dispatch stage's `strategy` to `"least_predicted_work"`. The default, `"static_one_group"`, doesn't look at keys.
2. In each related request, send the same `prompt_cache_key`, such as `"prompt_cache_key": "my-project"`.

A key that gets most of your traffic can overload one copy while the others sit idle.

**aLoRA prefix reuse** does the same across aLoRA adapters. These adapters start working at a trigger partway through the prompt, so the text before it can be shared. It needs [both names and the block size](#turn-features-on). See [automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#reuse-the-start-of-a-prompt-with-alora).

## Draft ahead and verify

A model normally writes one token per pass. With drafting, a cheap drafter guesses the next few tokens, and your model checks them all in one pass. It keeps the correct ones and replaces the first wrong one, so one pass can write several tokens. Your model decides every token.

Drafting needs a name in both files and a table in one:

1. At the top of `worker.toml` and `control.toml`, add `speculative_decoding` to the list:

   ```toml
   performance_enhancements = ["exact_prefix_reuse", "speculative_decoding"]
   ```

2. In `control.toml`, paste the [full `[speculative]` table](/fdc-cli/reference/configuration/#draft-ahead-with-speculative-decoding). Start with `strategy = "ngram"`, which needs no second model.

If a share α of guesses is right and the drafter guesses k tokens, one pass writes this many on average:

```text
(1 − α^(k+1)) / (1 − α)
```

With four guesses and 80% of them right, that's 3.36 tokens per pass. At 40%, it's 1.65. The time spent drafting comes off that gain. Try your own numbers in the [simulator](/fdc-cli/interactive-simulator/).

| `strategy` | Best for |
| --- | --- |
| `ngram`, `suffix` | Code edits, summaries, and other replies that repeat their input. They need no draft model. |
| `mtp`, `eagle3` | Models that come with matching draft layers. Drafting runs beside the model, with no network trip. |
| `draft_model` | Spare or spot machines running a small model. If a drafter leaves, your model carries on alone. |

Keep remote drafters on the same fast network as the model. Over a slow link, waiting for guesses takes longer than they save.

## Split prompt reading from replies

Reading a prompt (prefill) and writing a reply (decode) compete for the same hardware, so one long prompt can hold up every reply in progress.

With the **prefill and decode split**, one worker group reads the prompt, then sends its saved state to another group that writes the reply. You need at least two ready groups for the model. Add the name to the list in every `worker.toml` and `control.toml`:

```toml
performance_enhancements = ["exact_prefix_reuse", "pd_disaggregation"]
```

Each request pays for that transfer once. It's worth it when long prompts arrive while other people are chatting, and the groups share a fast link. For short prompts or a single user, leave it off.

With **ring context parallelism**, several groups each read part of one very long prompt and pass their state around a ring, so the reply starts sooner. Use `ring_context_parallel_prefill` in the same places. The groups need a fast link to each other.

## Measure the change

Set `performance_enhancements = []` in every worker and control config, restart the roles, and record a baseline. Then name one feature, or remove the line to test the defaults, and replay the same requests. [Turn on metrics](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai) and compare:

| Metric | What moves it |
| --- | --- |
| `gen_ai.server.time_to_first_token` | Prefix reuse, ring context, and cache-affine routing |
| `gen_ai.server.time_per_output_token` | Drafting, layer placement, and the prefill and decode split |
| `gen_ai.server.request.duration` | The whole request, from start to finish |

## Tune the network

Worker and control configs share these `[network]` settings. The defaults suit a LAN. Change them for long or lossy links.

| Setting | What it does |
| --- | --- |
| `congestion_controller` | Chooses `cubic`, `new_reno`, or `bbr`. |
| `initial_congestion_window_bytes` | Sets how much a new connection sends before its first acknowledgement. Requires `congestion_controller`. |
| `initial_rtt_micros` | Sets the first guess at the round-trip time, which helps on long links. |
| `segmentation_offload` | Hands packet splitting to the system, which frees CPU time on fast links. |
