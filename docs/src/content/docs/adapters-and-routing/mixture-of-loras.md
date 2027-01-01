---
title: Mixture-of-LoRAs
description: Load a set of adapters together and control where the gateway can send requests.
---

Tell your cluster which adapters to load together for a base model. If you use a gateway, you can also define where requests go and when they can use an external provider.

## Activate an adapter set

First [register the adapters](/fdc-cli/adapters-and-routing/adapter-lifecycle/) for the same base deployment. Repeat `--adapter` for every adapter you want in the set. FDC saves that choice. A worker group can serve it once the group has loaded the exact set.

The activation command reports the activation record. Save its revision for when you want to deactivate the set. You can also inspect an individual adapter to see its details.

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B
fdc adapter inspect ADAPTER_A
```

To stop serving the set, use the same base and adapters and pass the activation record's revision.

```sh
fdc adapter deactivate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B \
  --revision ACTIVATION_REVISION
```

:::note
Naming an activation atomically with `--as ALIAS` fails closed with `Unimplemented` until transactional alias binding is wired in control. See [automatic adapter loading and aLoRA](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/) for how workers prepare and cache adapters.
:::

## Route and provider command forms

A route helps the gateway choose where to send a request. It can use local rules to choose among available candidates. A provider can help choose a route, execute a model request, or do both.

:::note
Manage durable, revisioned routes and providers directly from the CLI (`fdc route` / `fdc provider`) through the gateway's HMAC-authenticated `/v1/admin/*` API, or configure initial routes in your [gateway config](/fdc-cli/reference/configuration/#gateway).
:::

These are the CLI forms for managing routes.

```sh
fdc route create --config ./route.toml
fdc route list
fdc route inspect ROUTE_ID
fdc route update --config ./route.toml
fdc route preview ROUTE_ID
fdc route explain ROUTE_ID
fdc route disable ROUTE_ID
fdc route remove ROUTE_ID
```

The provider command uses `--purpose` to distinguish route decisions (`decision`), model calls (`execution`), or both (`both`).

```sh
fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

## External API fallback

Your policy can authorize using an external service to choose a route or to run a model request. Those are separate permissions. Before sending work outside your cluster, FDC checks the request's privacy settings, what the caller can do, and which destinations are available. Private workloads stay within FDC. The gateway can pass ready alternatives in order to control, which makes the final decision about where the request can run.

To apply your gateway config, validate it and start the gateway. Validation prints `valid` when it succeeds.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
```

From another terminal, check the gateway's readiness. After validating changes, reload the config and check the counters.

```sh
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway status
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway reload
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway metrics
```
