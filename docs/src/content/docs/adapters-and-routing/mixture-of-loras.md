---
title: Mixture-of-LoRAs
description: Load a set of adapters together and control where the gateway can send requests.
---

Load several adapters together on one base model, and control where the gateway can send requests. This page lists the commands. For a walkthrough from adapter file to automatic routing, start with [Mix and match specialists](/fdc-cli/adapters-and-routing/mix-and-match-specialists/).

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

## Route and provider command forms

A route picks a destination for each request from a list of candidates, using your local rules. A provider is an outside service that chooses the route, runs the model request, or does both.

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

`--hint` needs the next engine release.

When you add a provider, `--purpose` sets its job: `decision` to choose routes, `execution` to run model requests, or `both`.

```sh
fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

## External API fallback

Private workloads stay within FDC. For everything else, your policy grants two separate permissions: one lets an external service choose a route, and the other lets it run the model request. Before any work leaves your cluster, FDC checks the request's privacy settings, the caller's permissions, and which destinations are available. The gateway ranks the options that are ready, and control makes the final choice.

To apply your gateway config, validate it and start the gateway. Validation prints `valid` when it succeeds.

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
