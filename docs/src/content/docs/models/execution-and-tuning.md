---
title: Execution and tuning
description: What each performance feature does, the exact setting that turns it on, and when it helps.
---

You don't have to tune anything to start. FDC splits a model across your machines by default, and `fdc create --model` turns on prompt reuse. Everything else on this page is opt-in. Each section says what the feature does, how to turn it on, and when it helps. To find out which ones fit your cluster, [run `fdc advise`](#ask-fdc-what-to-change).

## Turn features on

FDC starts with a set of defaults. To change them, name the features to add or remove at the top of `worker.toml` or `control.toml`, before any `[table]`, and restart the role. If you started with `fdc create --model`, both files are in `~/.fdc/hosts/default/`, or the folder named after your context. Stop the command, edit them, and run it again.

| What you write | What you get |
| --- | --- |
| Nothing | The engine's defaults, limited to what your config supports |
| `performance_enhancements_add = ["name"]` | The defaults, plus the features you name |
| `performance_enhancements_remove = ["name"]` | The defaults, without the features you name |
| `performance_enhancements = ["name"]` | Only the features you name. Every default is off. |
| `performance_enhancements = []` | Every feature off, for a clean baseline |

By default, FDC turns on prompt reuse once you set a block size, lossless compression of the data workers send each other, and other small speedups. [See every default](/fdc-cli/reference/configuration/#performance). The opt-in features below stay off until you add them.

This worker config keeps every default and adds aLoRA reuse:

```toml
performance_enhancements_add = ["alora_effective_prefix_reuse"]

[process]
runtime_prefix_block_tokens = 64
```

If you already have a `[process]` table, add the line to it. To add several features, put all their names in one list. You can add and remove in the same file, but don't combine either one with `performance_enhancements`. That stops the role from starting, and so does a misspelled name. See [performance settings](/fdc-cli/reference/configuration/#performance) for every name on this page and what it needs.

These add and remove settings are included in v0.4.2. On older v0.4.1 downloads, write the whole list in `performance_enhancements` and include `exact_prefix_reuse` to keep prompt reuse. [See what's new in v0.4.2](/fdc-cli/releases/whats-new/)

The [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) list every name, where it goes, and the settings it reads.

| Your problem | What to turn on | What decides the gain |
| --- | --- | --- |
| Replies stream too slowly | [Drafting](#draft-ahead-and-verify) | How many guesses are right, and how far away the drafter is |
| Long prompts hold up replies in progress | [Prefill and decode split](#split-prompt-reading-from-replies) | The speed of the link between the two groups |
| One prompt is too long for one worker to read quickly | [Ring context parallelism](#split-prompt-reading-from-replies) | The speed of the links between those workers |
| Repeat prompts go to a worker that hasn't seen them | [Cache-affine routing](#skip-repeated-prompt-work) | How much of each prompt repeats |
| Saved prompts are gone from memory before they're needed again | [Saving new blocks to disk](#save-new-prompt-blocks-to-disk-right-away) | How often old prompts come back, and the speed of your SSD |
| The model doesn't fit in memory | [Another machine](#pool-layers-across-machines), or [SSD streaming](#run-a-model-bigger-than-memory) | Memory across your machines, or the speed of your SSD |

## Ask FDC what to change

`fdc advise` looks at the traffic your cluster is serving, what your workers can do, and your current settings, then suggests changes that fit. Run it after you add a machine or when your traffic changes. It needs an operator connection, which `fdc create --model` sets up.

```sh
fdc advise
```

Each suggestion shows what FDC measured, anything that's in the way, and the exact lines or update to use. Depending on what it finds, it can suggest that you:

- let a model add copies instead of staying at one
- share requests between copies with `least_predicted_work`, once two or more groups are ready
- add a feature that fits your traffic, such as drafting or the prefill and decode split

Add `--watch` to leave it running and see new advice as machines join or traffic changes.

FDC can make some changes while the cluster runs. Those are marked `live_policy_update`. Copy the suggestion's ID, preview the update, then apply it:

```sh
fdc advise --apply --id RECOMMENDATION_ID --dry-run
fdc advise --apply --id RECOMMENDATION_ID
```

This makes one capacity or policy change. If the deployment has changed since FDC gave the advice, control refuses the update, so run `fdc advise` again. When a suggestion edits a config file, make the edit yourself and restart the role. See [every flag](/fdc-cli/reference/cli/#fdc-advise).

## Pool layers across machines

A model is a stack of layers that run in order. When it doesn't fit on one machine, FDC gives each worker a run of layers that fits in its memory. Each worker runs its layers and sends the result straight to the next one. GPUs, Macs, and CPU servers can hold different amounts of the same model.

This is on by default. To use it, [add a worker](/fdc-cli/networking-and-scale/networks-and-join-keys/#invite-and-enroll-a-device) and deploy a model. Each token crosses the network once for every boundary between machines, so keep workers that share a model on one LAN. In separate regions, run a full copy of the model in each.

## Run a model bigger than memory

By default, FDC only runs a model that fits in memory, on one worker or split across several. If it doesn't fit, you can add a machine or turn on SSD streaming.

**SSD streaming** keeps one or two layers in memory at a time and reads every layer from the SSD for each token. Add both names in `worker.toml`:

```toml
performance_enhancements_add = [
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

**MoE offload** is for mixture-of-experts models, which use only a few of their parts, called experts, for each token. FDC caches the experts used most recently and reads the others from the SSD as tokens need them. Add `moe_expert_caching` to `performance_enhancements_add` in `worker.toml`. If the model is bigger than the machine's memory, add `uncached_direct_weight_io` too. Replies slow down when the topic changes often, because more experts have to be read.

## Skip repeated prompt work

**Exact prefix reuse** saves the work FDC did on the start of a prompt. When a later request starts with the same tokens, FDC loads that work and reads only what's new. Coding agents gain the most, because they send the same system prompt and files on every turn. Put the text that doesn't change first, since reuse stops at the first difference.

`fdc create --model` turns this on. In a `worker.toml` you write yourself, set the block size. FDC saves and reuses prompts in whole blocks of this many tokens:

```toml
[process]
runtime_prefix_block_tokens = 64
```

**Cache-affine routing** matters when you run several copies of a model. Each copy remembers only the prompts it has read, so related requests should go to the same one. It takes two things:

1. In `policy.toml`, the dispatch stage needs `strategy = "least_predicted_work"`. New hosts made with `fdc create --model` already have it. If your file says `"static_one_group"`, change it, because that strategy doesn't look at keys.
2. In each related request, send the same `prompt_cache_key`, such as `"prompt_cache_key": "my-project"`.

A key that gets most of your traffic can overload one copy while the others sit idle.

**aLoRA prefix reuse** does the same across aLoRA adapters. These adapters start working at a trigger partway through the prompt, so the text before it can be shared. It needs [its name and the block size](#turn-features-on). See [automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#reuse-the-start-of-a-prompt-with-alora).

### Save new prompt blocks to disk right away

A worker can keep saved prompt blocks in RAM and on an SSD as well as in GPU memory. Normally a new block goes to RAM first and is written to disk only after it has been reused `nvme_reuse_threshold` times. A block that gets pushed out of RAM before then is lost, and the next request that needs it reads that text again.

With `kv_creation_tier_placement`, based on FlatCake, the worker offers each new block to RAM and queues it for the disk at the same time. A block that doesn't fit in RAM can still be saved to disk. This helps when many long prompts come back after a while, such as agent sessions that pause between turns.

It goes in `worker.toml` only, and needs the RAM and disk tiers:

```toml
performance_enhancements_add = ["kv_creation_tier_placement"]

[process]
runtime_prefix_block_tokens = 64

[state]
paged_kv_enabled = true
host_cache_bytes = 1073741824
nvme_cache_dir = "../state/kv-cache"
nvme_cache_bytes = 10737418240
nvme_reuse_threshold = 2
nvme_max_in_flight_writes = 2
```

Writes happen in the background and give way to other work:

- Blocks that have already been reused are written before new ones.
- Loading a block for a waiting request pauses new writes.
- When all `nvme_max_in_flight_writes` slots are taken, the blocks that save the most work per byte go first and the rest are skipped.
- New blocks never push other saved blocks off the disk. Once the disk tier is full, they're skipped.
- If most of what it writes is never used, the worker stops writing new blocks for a while, then tries again.

More blocks are written to the SSD than before, so expect more wear. See [the cache settings](/fdc-cli/reference/configuration/#keep-more-prompts-in-the-cache).

## Draft ahead and verify

A model normally writes one token per pass. With drafting, a cheap drafter guesses the next few tokens, and your model checks them all in one pass. It keeps the correct ones and replaces the first wrong one, so one pass can write several tokens. Your model decides every token.

Drafting needs its name in both files and a table in one:

1. At the top of `worker.toml` and `control.toml`, add `speculative_decoding`:

   ```toml
   performance_enhancements_add = ["speculative_decoding"]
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

Keep remote drafters on the same fast network as the model. Guesses have to cross the link before your model can check them, so drafting helps only when that takes less time than the guesses save.

### Draft on prompts longer than the draft model's context

A small draft model often has a shorter context than the model it drafts for. Once a prompt is longer than that, drafting stops and your model carries on alone.

With `bounded_draft_kv`, based on MagicDec, the draft model keeps only part of the conversation: the first few tokens and the most recent half of its context. It drops the middle whenever its memory fills up, and keeps guessing. Your model still checks every guess against the full conversation and decides every token. Guesses can miss more often when they depend on text the draft model has dropped.

Add it in `worker.toml`, and keep `speculative_decoding` in both files:

```toml
performance_enhancements_add = ["speculative_decoding", "bounded_draft_kv"]
```

It applies to `strategy = "draft_model"` when the draft model runs on the same worker as your model. The draft model has to use full attention. With a hybrid, recurrent, or sliding-window draft model, FDC drafts the ordinary way.

### Try several next tokens with EAGLE-3

EAGLE-3 normally guesses one chain of tokens, so a wrong guess early on wastes the rest. With `branched_eagle3`, it guesses a small tree instead: several options for the next token, and up to two for the one after that. Your model checks the whole tree in one pass and keeps the branch that matches, so it still decides every token.

1. In `worker.toml`, add the name, set a shared KV pool, and point to the EAGLE-3 head for your model:

   ```toml
   performance_enhancements_add = ["speculative_decoding", "branched_eagle3"]

   [process]
   runtime_pool_tokens = 16384

   [[eagle3_draft]]
   path = "heads/eagle3-a.gguf"
   sha256 = "HEAD_SHA256"
   target_artifact_digest = "sha256:TARGET_SHA256"
   ```

2. In `control.toml`, keep `speculative_decoding` in `performance_enhancements_add` and set these in the [`[speculative]` table](/fdc-cli/reference/configuration/#draft-ahead-with-speculative-decoding):

   ```toml
   strategy = "eagle3"
   max_width = 2
   max_nodes = 8
   tree_branch_threshold_rtt_micros = 0
   ```

The whole model has to run on one worker. Each extra branch borrows a free request slot and room in the KV pool, so set the deployment's `concurrency` above the number of requests you expect at once. When there's no room, or a request asks for exact repeatability, FDC guesses a single chain.

## Split prompt reading from replies

Reading a prompt (prefill) and writing a reply (decode) compete for the same hardware, so one long prompt can hold up every reply in progress.

With the **prefill and decode split**, one worker group reads the prompt, then sends its saved state to another group that writes the reply. You need at least two ready groups for the model. Add the name in every `worker.toml` and `control.toml`:

```toml
performance_enhancements_add = ["pd_disaggregation"]
```

Each request pays for that transfer once. It's worth it when long prompts arrive while other people are chatting, and the groups share a fast link. For short prompts or a single user, leave it off.

With **ring context parallelism**, several groups each read part of one very long prompt and pass their state around a ring, so the reply starts sooner. Add `ring_context_parallel_prefill` in the same places. The groups need a fast link to each other.

## Measure the change

Set `performance_enhancements = []` in every worker and control config, restart the roles, and record a baseline. Next, remove the line and replay the same requests to measure the defaults. Then use `performance_enhancements_add` to try one feature at a time. [Turn on metrics](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai) and compare:

| Metric | What moves it |
| --- | --- |
| `gen_ai.server.time_to_first_token` | Prefix reuse, ring context, and cache-affine routing |
| `gen_ai.server.time_per_output_token` | Drafting, layer placement, and the prefill and decode split |
| `gen_ai.server.request.duration` | The whole request, from start to finish |

## Let FDC test a change on live traffic

By default, FDC only gives [advice](#ask-fdc-what-to-change), which adds no work to your requests. If you'd rather have FDC test a change and keep it only when it wins, allow it in `control.toml`. There are two ways:

| | Bounded trials | Execution trials |
| --- | --- | --- |
| What FDC compares | Two ways to handle a request, using groups that are already running | Your running setup and a copy on a worker with different settings |
| What you need | At least two ready groups for the model | Another worker with the feature on and room for the copy |
| Where you set it | `[autonomous_optimization]` | `[[execution_trials.candidates]]` |

Both need limits from you. Testing stops when it reaches them.

### Bounded trials

FDC handles some requests the usual way and similar ones the new way, then compares the results. You list what it may try. This example tests the prefill and decode split:

```toml
performance_enhancements_add = ["pd_disaggregation"]   # At the top, and in every worker.toml too.

[autonomous_optimization]
mode = "bounded_trials"                    # The default, "suggest", only gives advice.
families = ["multi_group_treatments"]
authorized_treatments = ["pd_disaggregation"]
minimum_matched_samples = 20               # Comparisons FDC needs before it decides.
max_exploration_loss_nanos = 500000000     # How much slower one test answer may be: 0.5 seconds.
cumulative_budget_nanos = 20000000000      # Total time testing may cost: 20 seconds.
```

FDC keeps the change only if it's at least 5% better on one measure and no worse on the others. You can adjust both limits. It keeps checking a winner, and goes back to your usual setup if the winner gets worse.

FDC can also test drafting, aLoRA prompt reuse, saving new prompt blocks to disk, and other dispatch strategies. Saving blocks to disk also needs `storage_write_authorized = true`, because it writes more to your SSD. See [what each one needs](/fdc-cli/reference/configuration/#let-control-run-bounded-trials).

### Execution trials

An execution trial tests a worker feature. Turn the feature on for a spare worker and leave it off where the model runs now. FDC copies one worker's share of the model to the spare. With `baseline_mode = "incumbent"`, your running setup keeps serving beside the copy, and FDC compares the two on matching requests.

Choose what counts as better with `policy_metric`:

| `policy_metric` | What has to improve |
| --- | --- |
| `ttft` | Time to the first token |
| `complete_answer` | Time to the whole answer |
| `itl` | The gap between tokens |
| `goodput` | Tokens per second over the whole answer |

If the copy wins, it serves the kind of request you tested, and your existing setup serves everything else. FDC keeps watching. If the copy gets worse later, FDC lets it finish its requests and closes it. Your existing setup isn't touched.

Set `max_deployment_exploration_loss_nanos` to cap the total for all the trials on a deployment. FDC saves that total, so restarting control doesn't reset it. Copy the [full example](/fdc-cli/reference/configuration/#trial-a-feature-on-live-traffic).

## Tune the network

Worker and control configs share these `[network]` settings. The defaults suit a LAN. Change them for long or lossy links.

| Setting | What it does |
| --- | --- |
| `congestion_controller` | Chooses `cubic`, `new_reno`, or `bbr`. |
| `initial_congestion_window_bytes` | Sets how much a new connection sends before its first acknowledgement. Requires `congestion_controller`. |
| `initial_rtt_micros` | Sets the first guess at the round-trip time, which helps on long links. |
| `segmentation_offload` | Hands packet splitting to the system, which frees CPU time on fast links. |
