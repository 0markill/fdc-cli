---
title: Mix and match specialists
description: Host one open-weight base model, add small adapters for different jobs, and combine them or let a route pick one.
---

Running a separate large model for every job takes memory you may not have. With FDC you host one open-weight base model and add small adapters to it: one for code review, one for contracts, one for your house style. An adapter, or LoRA, is a small file of extra weights trained for one job. This page calls a base model with an adapter applied a specialist. The base model loads once and every specialist shares it, though each one still takes some memory of its own while it's loaded.

| What you want | What to use |
| --- | --- |
| One specialist, or a fixed combination, under its own model name | [A name from `--as`](#2-register-and-name-your-specialists) |
| Your own mix for a single request | [A `lora` list in the request](#3-blend-specialists-in-one-request) |
| One model name that picks a specialist for you | [A gateway route](#4-let-a-gateway-pick-the-specialist) |

## 1. Prepare an adapter

FDC serves adapters as GGUF files. If yours already is one, skip to the next step. Otherwise, install the optional [adapter toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/) and run the command that fits.

Convert a PEFT adapter you trained or downloaded. `base.json` describes the base model it was trained on.

```sh
fdc adapter convert ./peft-rust-reviewer --base ./base.json --out ./rust-reviewer.gguf
```

Merge two compatible adapters into one file. The number after each path is its weight.

```sh
fdc adapter merge ./rust-reviewer.gguf=0.7 ./security.gguf=0.3 \
  --out ./rust-security.gguf --method ties
```

Carry an adapter over to a new base model:

```sh
fdc adapter transfer ./house-style.gguf --source-base ./source.json --to ./target.json \
  --out ./house-style-v2.gguf --cache ./decompositions --mode align \
  --eval ./eval.toml --evaluator ./eval-bridge --trust ./trust.json
```

A merged or transferred file is a new adapter, and it can be worse than the ones you started with. [Evaluate it](/fdc-cli/adapters-and-routing/adapter-toolkit/#evaluate-before-serving) on your own examples before you serve it.

## 2. Register and name your specialists

Put each file where the base model's workers can read it, then register it. You choose the adapter ID, which has to be a UUIDv7. The hash and size pin the exact file.

```sh
fdc adapter register RUST_ADAPTER_ID --base DEPLOYMENT_ID \
  --revision adapter-r1 --digest-algorithm sha256 --digest ADAPTER_SHA256 \
  --byte-length ADAPTER_BYTES --source models:adapters/rust-reviewer.gguf
```

To register several at once, list them in a manifest and run [`fdc adapter sync`](/fdc-cli/adapters-and-routing/adapter-lifecycle/#bulk-sync).

Then activate each specialist and give it a model name:

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter RUST_ADAPTER_ID \
  --as code-reviewer
fdc adapter activate --base DEPLOYMENT_ID --adapter WRITING_ADAPTER_ID \
  --as writing-coach
```

Any client can now ask for `code-reviewer` or `writing-coach` like any other model, including Claude Code and other tools that use Anthropic Messages.

An aLoRA is an adapter that only takes effect partway through the prompt. If your specialists are aLoRA adapters, FDC can reuse the part of a prompt the base model has already read when you switch between them. [Turn on aLoRA reuse](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#reuse-the-start-of-a-prompt-with-alora) to get this.

## 3. Blend specialists in one request

Activate the adapters you want to blend as a set. Activating each one separately isn't enough.

```sh
fdc adapter activate --base DEPLOYMENT_ID \
  --adapter RUST_ADAPTER_ID --adapter WRITING_ADAPTER_ID
```

Then send the base model's name with a `lora` list. Each entry takes an adapter ID and a scale, which sets how strongly that adapter applies. You can change the scales on every request without activating anything again.

```sh
curl -sS https://control.example.org:8443/v1/chat/completions \
  -H "Authorization: Bearer $FDC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen-32b",
    "lora": [
      { "id": "RUST_ADAPTER_ID", "scale": 0.7 },
      { "id": "WRITING_ADAPTER_ID", "scale": 0.3 }
    ],
    "messages": [
      { "role": "user", "content": "Review this change and write release notes in plain English." }
    ]
  }'
```

This works on `/v1/chat/completions`, `/v1/responses`, and `/v1/completions`. On Anthropic Messages, use a name from `--as` instead.

If the request fails, check these first:

- `503` with `ADAPTER_NOT_READY` means no worker group is serving that exact set. Check that you activated those adapters together, or wait for the set to finish loading. An adapter with a scale of `0` doesn't count as part of the set.
- `400` with `alora_not_runnable` means every adapter in the blend is an aLoRA and more than one has a positive scale. Use one aLoRA at a time, or include a plain LoRA in the set.

## 4. Let a gateway pick the specialist

A [gateway route](/fdc-cli/networking-and-scale/federation-and-gateway/) gives your apps one model name, such as `assistant-auto`, and chooses a specialist for each request. The gateway decides in this order:

1. **Who's asking.** It drops every specialist the caller isn't allowed to use. For a private request, it also drops anything that would run outside your clusters.
2. **Your rules.** If the request carries a hint you've written a rule for, such as `task=review`, the rule picks the specialist.
3. **A decision model, if you set one.** It ranks the specialists that are left. A chat model sees their names, the route name, and the request's hints. A [decision model hosted on your cluster](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster) sees only the hints you allow. Neither sees the prompt.
4. **Your fallback.** If nothing has decided yet, `on_decision_error` says whether to refuse the request, go by priority, or use the base model.

Add the route to `gateway.toml`:

```toml
[[routes]]
route_id = "assistant-auto"
enabled = true
base_model = "qwen-32b"
# When no rule matches, go by ready, then by priority.
on_decision_error = "local_rule_fallback"

# adapter_ids says what to warm. Leave `ready` out, or nothing is warmed.
[[routes.candidates]]
candidate_id = "code-reviewer"
base_model = "qwen-32b"
adapter_ids = ["RUST_ADAPTER_ID"]
priority = 20

[[routes.candidates]]
candidate_id = "writing-coach"
base_model = "qwen-32b"
adapter_ids = ["WRITING_ADAPTER_ID"]
priority = 15

# The base model is always loaded, so it catches everything else.
[[routes.candidates]]
candidate_id = "qwen-32b"
base_model = "qwen-32b"
priority = 5
ready = true

[[routes.local_rules]]
rule_id = "reviews"
required_hints = { task = "review" }
target_model = "code-reviewer"

[[routes.local_rules]]
rule_id = "writing"
required_hints = { task = "writing" }
target_model = "writing-coach"
```

With this route, a request hinted `task=review` goes to `code-reviewer`. A request with no hint goes to the base model, because it's the only candidate marked `ready`. To have a model choose when no rule matches, [add a decision model](/fdc-cli/networking-and-scale/federation-and-gateway/#use-a-decision-model-to-pick-specialists).

If the chosen specialist isn't loaded yet, the request runs on the next candidate that is ready. With [background warming](/fdc-cli/networking-and-scale/federation-and-gateway/#warm-cold-specialists-in-the-background) set up, the gateway also asks the cluster to load the specialist for later requests.

Preview a hint before you send real traffic. This doesn't run a specialist. It reads the gateway's address from [your active context](/fdc-cli/networking-and-scale/federation-and-gateway/#change-routes-while-it-runs).

```sh
fdc route preview assistant-auto --hint task=review
```

Then launch a tool against the route:

```sh
fdc run --gateway ./gateway-client.toml codex -- codex --model assistant-auto
```

## 5. Choose from the prompt itself

The gateway never reads prompts, so it can't tell a contract from a code review unless the request says so. If your app should decide from the user's words, make two calls:

1. Send the message to a small model on your own cluster and ask for one of the hints you wrote rules for, such as `review` or `writing`.
2. Send the real request to `assistant-auto` through `fdc run --gateway` with that answer in a header: `x-fdc-route-hint: task=review`.

Both calls stay on your clusters as long as the models do. The first call adds its own wait to every request, so keep the model small and its answer short. Check the answer against your list of hints before you use it.

If you don't run a gateway, use the answer to pick a name from `--as` or a `lora` list instead.

## Where to go next

- [Federation and gateway](/fdc-cli/networking-and-scale/federation-and-gateway/): set up a gateway, a decision model, and background warming.
- [Mixture-of-LoRAs](/fdc-cli/adapters-and-routing/mixture-of-loras/): commands for adapter sets, routes, and providers.
- [Automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/): how workers load adapters and reuse prompts.
- [Adapter toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/): convert, resize, merge, transfer, and evaluate adapters.
