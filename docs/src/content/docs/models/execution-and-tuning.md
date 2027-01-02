---
title: Execution and tuning
description: What each performance feature does, the exact setting that turns it on, and when it helps.
---

You don't have to tune anything to start. FDC splits a model across your machines by default, and `fdc create --model` turns on prompt reuse. Everything else on this page is opt-in, except [disk-streaming acceleration](#disk-streaming-acceleration), which is permitted by default but only runs once you turn on streaming. Each section says what the feature does, how to turn it on, and when it helps. To find out which ones fit your cluster, [run `fdc advise`](#ask-fdc-what-to-change).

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

The SSD sets the speed. A 42 GB model on a 7 GB/s drive takes at least 6 seconds per token. FDC also checks everything it reads against a SHA-256 digest before using it. [Disk-streaming acceleration](#disk-streaming-acceleration) covers how newer engines overlap that check with reading and compute.

Once a model is deployed, `fdc discover` shows its memory tier:

| Tier | What it means |
| --- | --- |
| `RESIDENT` | The model file fits in one worker's free memory. |
| `unknown` | It doesn't fit in one worker, or no worker has reported its memory yet. The model can still run split across workers, or from disk with SSD streaming on. |

To see whether the model is taking requests, [check its `readiness`](/fdc-cli/models/discovery-and-catalogs/#find-a-model).

**MoE offload** is for mixture-of-experts models, which use only a few of their parts, called experts, for each token. FDC caches the experts used most recently and reads the others from the SSD as tokens need them. Add `moe_expert_caching` to `performance_enhancements_add` in `worker.toml`. If the model is bigger than the machine's memory, add `uncached_direct_weight_io` too. Replies slow down when the topic changes often, because more experts have to be read.

## Disk-streaming acceleration

A worker that [streams weights from disk](#run-a-model-bigger-than-memory) reads each part of the model, checks it against its SHA-256 digest, and then computes with it. Four worker enhancements overlap, combine, or avoid parts of that work. FDC times each one on your own file and disk, and uses it only where it's faster.

:::note[Newer than v0.4.2]
These four enhancements landed in the engine after v0.4.2, so the v0.4.2 downloads don't include them. Don't name them in a v0.4.2 `worker.toml`, because a name the worker doesn't know stops it from starting. SSD streaming itself is in v0.4.2.
:::

| Enhancement | Engine bit | What it does | What you gain |
| --- | --- | --- | --- |
| `parallel_verified_streaming` | 60 | Hashes each extent on the I/O lane that read it, while the next extent loads and the stage computes | Hashing no longer waits in line with compute |
| `batched_direct_storage_io` | 61 | Submits two neighboring extents to the operating system as one batch | Less submission work per byte, on disks where the batch is faster |
| `verified_sweep_scheduling` | 62 | Plans reads, prefetch, and eviction around the extents that consumers share | Fewer repeated reads and hashes, and data that's costly to reload stays in memory longer |
| `selective_streaming_layouts` | 63 | Reads two neighboring extents of the original file as one larger read | Fewer reads, with no second copy of the model on disk |

An extent is a block of the model file with its own SHA-256 digest. FDC picks its size from a storage probe when the worker starts.

None of this raises your SSD's read speed, which is still the limit.

### When they apply

On by default means permitted by default. These enhancements don't turn streaming on. They apply only to a stage that streams, which takes one of these:

- `streaming_weight_residency` is on, and the model is a Llama or Qwen3.5 model.
- An MoE residency feature, such as `moe_expert_caching`, is active.
- The stage hosts MoE experts for other workers, with `uncached_direct_weight_io` on.

Those features are off by default, so a worker with no overrides doesn't stream. To stream a dense model with all four enhancements permitted, turn on streaming in `worker.toml`:

```toml
performance_enhancements_add = ["streaming_weight_residency", "uncached_direct_weight_io"]
```

`batched_direct_storage_io` needs `uncached_direct_weight_io`. Without it, the worker still starts, and the batch path reports `Disabled`. The other three work with buffered or uncached reads.

A stage that fits in memory pays nothing for these defaults. It creates no streaming store, runs no comparison, and reserves no extra memory. If your config can't stream at all, the worker doesn't probe native storage backends either.

### What each one does

**`parallel_verified_streaming`** hashes on the lane that completed the read, so the check overlaps with prefetch and compute. It needs a storage queue deeper than 1. A verified result belongs to one scan of one file, so it can't vouch for bytes from another scan. Expect higher CPU use while it runs, because hashing and compute happen at the same time.

**`batched_direct_storage_io`** uses the native path for your platform:

| Platform | Native batch path | Detected, but not used for reads |
| --- | --- | --- |
| macOS 13 or later | `MTLIOCommandQueue` | None |
| Linux | `io_uring` with registered files and fixed buffers | NVIDIA GDS (`cuFile`) |
| Windows | Overlapped, unbuffered `ReadFile` | DirectStorage |

DirectStorage and GDS are discovery seams only. FDC can find their libraries, but no read goes through them yet, and finding them doesn't mark them as available. On every platform, data still passes through host memory instead of going straight to GPU memory.

When the worker starts, it compares native pairs with two ordinary reads running at once, on the disk that holds your artifact cache. It hashes every byte both ways, and a result counts only when the operating system's physical-read counter matches the bytes read. Each stage then repeats the comparison on its own file.

**`verified_sweep_scheduling`** counts each shared extent once, and reuses a verified extent that's still in memory instead of reading and hashing it again. When memory runs short, it weighs how long each extent would take to read and verify again. For MoE speculation with `moe_front_pass_prediction`, it also prices the draft width: the extra expert reads, the cost of a rejected draft, and the request's deadline. FDC measures it against a matched baseline, which makes the same reads from the same warm state.

**`selective_streaming_layouts`** reads pairs through `CoDemandPack::raw_pairs`, a view over the original model file that's tied to the current scan. A stage uses either this or native batching, whichever measured faster. It has three limits today:

- **No separate pack files.** The runtime can accept one if every descriptor matches the trusted scan and the pack measured faster, but FDC doesn't include a pack builder yet.
- **Q and K tensors are still read.** Skipping them is deferred until the native graph can prove it's in a terminal state, with no continuation or KV owed.
- **No CPU zstd compression.** It was slower than raw reads on all nine real GGUF tensors in the [prototype](#prototype-measurements).

### How FDC picks and falls back

Before a streaming stage goes live, the worker times each permitted enhancement against the best combination so far. It uses the stage's own file, queue, and verifier, and reads up to three extents. An enhancement is selected only if it's faster. The comparison needs temporary host memory for about six extents. If that doesn't fit, FDC skips it and loads the stage without the enhancements.

- **Integrity checks never relax.** Every extent read from disk has to pass SHA-256 before its bytes are used. A mismatch fails the read.
- **A path that fails is withdrawn.** If a batch or paired read fails, FDC stops using that enhancement for the life of the prepared stage and carries on with ordinary verified reads. Running out of spare memory or cancelling a read doesn't withdraw it.
- **Measurements expire.** They last for the session lease time that was left when the stage was prepared. After that, the stage uses ordinary verified reads and reports `Stale`. A later calibration run measures again. It brings the previous set back only if every member wins again, and it never adds an enhancement.

### Turn them off

To remove one and keep your other defaults, name it in `worker.toml`:

```toml
performance_enhancements_remove = ["batched_direct_storage_io"]
```

To remove all four:

```toml
performance_enhancements_remove = [
  "parallel_verified_streaming",
  "batched_direct_storage_io",
  "verified_sweep_scheduling",
  "selective_streaming_layouts",
]
```

`performance_enhancements = []` turns off every worker enhancement, including the ones that have nothing to do with streaming. These names only go in `worker.toml`. Control refuses to start if `control.toml` lists one.

### Check what a stage selected

`fdcctl` comes with the host package. Point `--config` at your context's `client.toml`, then ask about a worker or a whole deployment. `fdc host status` prints worker IDs, and `fdc models` prints deployment IDs.

```sh
fdcctl --config ~/.fdc/contexts/default/client.toml worker get WORKER_ID
fdcctl --config ~/.fdc/contexts/default/client.toml deployment get DEPLOYMENT_ID
```

Look for lines like these:

```text
streaming_capability feature=batched_direct_storage_io backend=MacOsMetalIoQueue available=true authorized=true
streaming feature=batched_direct_storage_io backend=MacOsMetalIoQueue eligible=true selected=true measured_unix_millis=1798858800000 fallback=none
```

For a worker, `streaming_capability` shows what it can use, and `streaming` shows what each streaming stage selected. For a deployment, FDC combines the stages that report, so `eligible` and `selected` are true only if all of them agree. A stage that fits in memory has no `streaming` lines.

`selected=true` means the path is eligible and has served a read. Otherwise, `fallback` can tell you why:

| `fallback` | What it means |
| --- | --- |
| `Disabled` | Your config removed it, or native batching is missing `uncached_direct_weight_io` |
| `Unavailable` | The backend doesn't work here, or the stage has no native batch plan, for example because batching lost at startup |
| `Incompatible` | The stage or file can't use it, for example a file shorter than two extents |
| `Unfunded` | The memory it needs didn't fit |
| `Unmeasured` | No comparison has finished for this stage |
| `Slower` | It didn't beat the alternative |
| `Stale` | Its measurement expired |
| `Failed` | It failed and was withdrawn |

### Prototype measurements

These numbers tested the ideas in a standalone program. They aren't FDC benchmarks, and no end-to-end FDC speedup has been measured for these enhancements.

The program ran on the CPU of one Apple M1 Max with 32 GiB of RAM, with cold reads from NVMe. The first three rows use `Qwen3-0.6B-Q8_0`. The last uses nine tensors sampled from several GGUF files. Times are medians, and a run counted only when the disk bytes reported by the operating system matched the bytes read.

| Prototype comparison | Baseline | Treatment |
| --- | ---: | ---: |
| Read, hash, and copy 268 MB: one reader, then four | 266.1 ms | 99.5 ms |
| Second output step for two sequences: hashing in order, then overlapped, both with a copy | 357.2 ms | 197.0 ms |
| Disk bytes per output: separate passes, then one shared pass | 634.3 MB | 317.1 MB |
| Nine GGUF tensors: raw reads, then CPU zstd | Faster on 9 | Faster on 0 |

Keep these limits in mind:

- Overlapped hashing read the same number of bytes, but raised CPU use from 137% to 250% of one core.
- The shared-pass saving includes request batching, which FDC could already do.
- The prototype read files with `pread` only. It says nothing about Metal I/O, `io_uring`, Windows, or GDS.
- FDC's dense streaming covers Llama and Qwen3.5 models, not Qwen3, so you can't repeat this exact test in FDC.

Each stage's own comparison decides what it uses on your hardware. To see the effect on your requests, [measure the change](#measure-the-change).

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
