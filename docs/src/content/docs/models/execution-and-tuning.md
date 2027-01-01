---
title: Execution and tuning
description: What each FDC execution feature does when you turn it on, and the tradeoff that decides whether it pays off.
---

FDC runs well with no tuning. Pooling and SSD streaming are already on, and exact prefix reuse starts once you give it a block size. This page covers what they do for you, then the features you opt in to when your traffic calls for them.

## Turn features on

Name opt-in features in `performance_enhancements`, at the top of your worker and control configs and before any table. Your list replaces the worker's default, `exact_prefix_reuse`, so keep that name in it. This worker config reuses repeated prompts and adds aLoRA prefix reuse:

```toml
performance_enhancements = ["exact_prefix_reuse", "alora_effective_prefix_reuse"]

[process]
runtime_prefix_block_tokens = 64
```

Both names need `runtime_prefix_block_tokens`. Add it to your existing `[process]` table, then restart the roles to apply the change. See [performance settings](/fdc-cli/reference/configuration/#performance) for its limits.

The [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) list every name, where it goes, and the settings it reads.

| Your problem | Turn on | What governs the gain |
| --- | --- | --- |
| Replies stream too slowly | [Drafting](#draft-ahead-and-verify) | How often the target accepts a draft, and the round trip to the drafter |
| Long prompts stall active chats | [Prefill and decode split](#split-prompt-reading-from-replies) | Bandwidth between the two groups |
| One prompt is too long for one worker to read quickly | [Ring context parallelism](#split-prompt-reading-from-replies) | Bandwidth between the workers in the ring |
| Repeat prompts land on cold workers | [Cache-affine routing](#skip-repeated-prompt-work) | How much of each prompt repeats |
| A mixture-of-experts model is bigger than your GPU | [MoE offload](#run-a-model-bigger-than-memory) | Expert cache hit rate |

## Pool layers across machines

Each worker holds a run of layers and passes its result straight to the next worker. GPUs, Macs, and CPU servers can hold different amounts of the same model, and control stays out of the token path.

Every boundary between machines adds one network hop per pass. Keep the workers that share a model on one LAN, and use separate replica groups across regions.

## Run a model bigger than memory

**SSD streaming** is on by default. Workers keep as many layers in memory as they can and read the rest from NVMe for every pass. The model runs instead of failing to load, and disk read speed sets the pace of the streamed layers. Each layer you move into memory makes every token faster.

Once a model is deployed, `fdc discover` shows its memory tier:

| Tier | What it means |
| --- | --- |
| `RESIDENT` | The model file fits in one worker's free memory. |
| `unknown` | It doesn't fit in one worker, or no worker has reported its memory yet. The model still runs if it's split across workers or streamed from disk. |

To see whether the model is taking requests, [check its `readiness`](/fdc-cli/models/discovery-and-catalogs/#find-a-model).

**MoE offload** is opt-in. Mixture-of-experts models use a few experts per token, so FDC keeps the busy ones in GPU memory and fetches the others as tokens need them. Speed follows the cache hit rate: steady topics reuse the same experts, and mixed traffic fetches more.

## Skip repeated prompt work

**Exact prefix reuse** is in the worker's default feature list, and it starts once you set `runtime_prefix_block_tokens` in the worker's `[process]` table. When a request starts with the same tokens as an earlier one, FDC loads the saved KV blocks and reads only what's new, in whole blocks of that size. Coding agents gain the most, because they send the same system prompt and repo context on every turn. Put the stable text first, since reuse stops at the first token that differs.

**Cache-affine routing** is opt-in. Requests that carry the same `prompt_cache_key` go to the worker group that already holds their prefix. When several arrive together, prefix coalescing computes the shared part once. The tradeoff is balance: a popular key concentrates load on one group.

**aLoRA prefix reuse** is opt-in and builds on exact prefix reuse, so it needs [both names and the block size](#turn-features-on). Switching between compatible adapters keeps the shared prompt warm up to each adapter's trigger. See [automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#reuse-the-start-of-a-prompt-with-alora).

## Draft ahead and verify

Drafting is opt-in. A cheap drafter proposes the next few tokens, and the target checks them all in one parallel pass. It keeps the ones it agrees with and replaces the first miss, so one pass can write several tokens. The target has the final say on every token.

With acceptance rate α and k drafted tokens, a pass writes this many tokens on average:

```text
(1 − α^(k+1)) / (1 − α)
```

At 80% acceptance and four drafted tokens, that's 3.36 tokens per pass. At 40%, it's 1.65. Subtract the time spent drafting to get your real gain. Try your own numbers in the [simulator](/fdc-cli/interactive-simulator/).

| Drafter | Best for |
| --- | --- |
| N-gram, SuffixDecoding, and REST | Code edits, summaries, and other replies that repeat their input. They need no draft model. |
| MTP and local EAGLE-3 | Models with matching draft heads. Drafting stays beside the target, so there is no extra round trip. |
| Elastic leased drafters | Spare or spot machines running a small model. FDC widens or narrows the draft window as the round trip changes, and the target carries on alone if a drafter leaves. |

Place remote drafters close to the target. A long round trip costs more than the accepted tokens save.

## Split prompt reading from replies

**Prefill and decode split** is opt-in. One group reads prompts and another writes replies, so a long prompt no longer interrupts replies already streaming. The prefill group sends its KV state to the decode group in bulk or a window of layers at a time.

Each request pays for that transfer once. The split pays off when long prompts arrive alongside active chats and the two groups share a fast link. For short prompts or a single user, leave it off.

**Ring context parallelism** is opt-in. Several workers each read part of one very long prompt and pass KV state around a ring. The first token arrives sooner, and the workers need a fast link to each other.

## Measure the change

Record a baseline, turn on one feature, and replay the same requests. [Turn on metrics](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai) and compare:

| Metric | What moves it |
| --- | --- |
| `gen_ai.server.time_to_first_token` | Prefix reuse, ring context, and cache-affine routing |
| `gen_ai.server.time_per_output_token` | Drafting, layer placement, and the prefill and decode split |
| `gen_ai.server.request.duration` | Everything together, as your users feel it |

## Tune the network

Worker and control configs share these `[network]` settings. The defaults suit a LAN. Change them for long or lossy links.

| Setting | What it does |
| --- | --- |
| `congestion_controller` | Chooses `cubic`, `new_reno`, or `bbr`. |
| `initial_congestion_window_bytes` | Sets how much a new connection sends before its first acknowledgement. Requires `congestion_controller`. |
| `initial_rtt_micros` | Gives the transport a starting round-trip estimate, which helps on long links. |
| `segmentation_offload` | Hands packet splitting to the system, which frees CPU time on fast links. |
