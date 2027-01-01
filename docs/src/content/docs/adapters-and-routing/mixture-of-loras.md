---
title: Mixture-of-LoRAs
description: Run several adapters on one base model at once, and manage the routes that choose between them.
---

An adapter, or LoRA, is a small file that changes how a base model behaves, such as making it better at code review. A mixture of LoRAs applies several to the same base model at once, so one reply can draw on all of them.

This page lists the commands for adapter sets, routes, and providers. For a walkthrough from adapter file to automatic routing, start with [Mix and match specialists](/fdc-cli/adapters-and-routing/mix-and-match-specialists/).

## Activate an adapter set

First [register the adapters](/fdc-cli/adapters-and-routing/adapter-lifecycle/) for the same base deployment. Repeat `--adapter` for every adapter you want in the set. A worker group starts serving the set once it has loaded every adapter in it.

Activation prints a revision. Save it, because you need it to deactivate the set.

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B
fdc adapter inspect ADAPTER_A
```

To stop serving the set, use the same base and adapters and pass the activation record's revision.

```sh
fdc adapter deactivate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B \
  --revision ACTIVATION_REVISION
```

### Give the set a model name

Add `--as` to serve the set under a name of its own. Clients send that name as `model` and get the base model with every adapter in the set applied, with no adapter IDs in the request.

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B \
  --as code-reviewer
```

Pick a name without spaces that no deployment or other adapter set is using. You can also name a set that's already active by running the command again with `--as`.

The name always means the exact adapter files you activated. Deactivating the set or draining one of its adapters frees the name. So does [replacing an adapter](/fdc-cli/adapters-and-routing/adapter-lifecycle/#replace-or-remove), once workers switch to the new file. Run the command again to put the name on the new version.

### Blend adapters per request

Once a set is active, a request can weight its adapters differently. Send the base model's name and a `lora` list with one `{ "id": "ADAPTER_ID", "scale": 0.7 }` entry for each adapter. This works on `/v1/chat/completions`, `/v1/responses`, and `/v1/completions`. On `/v1/messages`, use a name from `--as`.

The adapters with a scale above or below zero have to match a set you activated together. If they don't, the request gets `503` with `ADAPTER_NOT_READY`. A set made up only of aLoRA adapters runs one at a time, so give exactly one of them a positive scale. See [a full request](/fdc-cli/adapters-and-routing/mix-and-match-specialists/#3-blend-specialists-in-one-request).

See [automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/) for how workers prepare and cache adapters.

## Manage routes and providers

A route is a model name, such as `assistant-auto`, that stands for a list of candidates. When a request uses that name, the [gateway](/fdc-cli/networking-and-scale/federation-and-gateway/) picks one of them using your rules. A provider is a model endpoint the gateway can use to choose between candidates, to run requests, or both. It can be on your own cluster or outside it.

Set your first routes in the [gateway config](/fdc-cli/reference/configuration/#gateway). After that, manage them from the CLI while the gateway runs. Your changes survive reloads and restarts, and from the first one on they replace the routes in `gateway.toml`. These commands find the gateway through [your active context](/fdc-cli/networking-and-scale/federation-and-gateway/#change-routes-while-it-runs).

```sh
fdc route create --config ./route.toml
fdc route list
fdc route inspect ROUTE_ID
fdc route update --config ./route.toml
fdc route preview ROUTE_ID --hint task=review
fdc route explain ROUTE_ID
fdc route disable ROUTE_ID
fdc route remove ROUTE_ID
```

When you add a provider, `--purpose` sets its job: `decision` to choose routes, `execution` to run model requests, or `both`. `fdc provider test` checks providers with an `http` or `https` endpoint. It can't check a [decision model on your own cluster](#let-a-decision-model-pick-the-mixture).

```sh
fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

### Let a decision model pick the mixture

A route's candidates can be adapter sets you named with `--as`, so choosing a candidate chooses a whole mixture. When no rule matches, a [decision model deployed on your own cluster](/fdc-cli/models/deploying-models/#serve-a-decision-model) can make that choice. Add it as a provider, then name it on the route with `decision_provider_id`:

```toml
provider_id = "chooser"
kind = "local_deployment"
endpoint = "fdc://018f0000-0000-7000-8000-000000000010"   # The cluster's cell_id in directory.json.
model = "small-decider"
purpose = "decision"
locality = "local"
credential_ref = ""
timeout_ms = 2000
enabled = true
abstain_below = 0.6
routing_hint_keys = ["task"]
```

The model never sees your adapters. The gateway sends only the hints named in `routing_hint_keys` and numbers the candidates `c0`, `c1`, and so on. It turns the answer back into the candidate you configured, so the model can't change which adapters are in a set or how they're weighted.

If the model isn't sure enough, can't be reached, or takes longer than `timeout_ms`, the gateway tries the route's `local_decision_provider_id`, then follows [`on_decision_error`](/fdc-cli/networking-and-scale/federation-and-gateway/#use-a-decision-model-to-pick-specialists). See [the full setup](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster).

### Validate and run the gateway

Check your gateway config, then start the gateway. Validation prints `valid` when it succeeds.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
```

From another terminal, check the gateway's readiness, reload `directory.json`, and check its counters:

```sh
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway status
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway reload
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway metrics
```

To call the gateway from your own script, [get a token with `fdc gateway delegate`](/fdc-cli/networking-and-scale/federation-and-gateway/#call-the-gateway-directly-over-https).

## External API fallback

When your own workers can't take a request, control can send it to an outside API instead. This is off by default. To turn it on:

1. In `control.toml`, [add the provider](/fdc-cli/reference/configuration/#send-work-to-an-external-provider) with its address, its API key file, and the models it can stand in for.
2. In `policy.toml`, [set `external_route_allowed = true`](/fdc-cli/reference/configuration/#allow-an-external-provider) and list the reasons a request may leave, such as `no_placement` (no worker can run the model) or `overloaded`.

FDC keeps a request on your cluster if it's marked private or the caller's credentials don't allow outside providers.
