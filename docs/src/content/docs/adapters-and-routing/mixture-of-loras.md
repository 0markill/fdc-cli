---
title: Mixture-of-LoRAs
description: Activate an exact set of adapters and control gateway routing and fallback.
---

## Activate an adapter set

Register adapters for the same base deployment first. Repeat `--adapter` for the exact set.

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B
fdc adapter inspect ADAPTER_A
fdc adapter deactivate --base DEPLOYMENT_ID --adapter ADAPTER_A --adapter ADAPTER_B \
  --revision ACTIVATION_REVISION
```

Activation establishes durable intent. A ready group can serve once it has prepared that exact set. The CLI parses `--as ALIAS`, but the current activation handler supports the unaliased form only. Check [elastic residency](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/) for adapter preparation and aLoRA eligibility.

## Route and provider command forms

```sh
fdc route create --config ./route.toml
fdc route list
fdc route inspect ROUTE_ID
fdc route update --config ./route.toml
fdc route preview ROUTE_ID
fdc route explain ROUTE_ID
fdc route disable ROUTE_ID
fdc route remove ROUTE_ID

fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

`--purpose` accepts `decision`, `execution`, or `both`. The gateway design separates providers that can choose a route from providers that can execute a model call. Local rules, candidate eligibility, request policy and home-cell admission determine which alternatives can be used.

The current unified CLI forwards these forms to the optional gateway, whose standalone parser accepts only `serve`, `validate`, `status`, `reload` and `metrics`. Configure routes through the gateway’s startup document and reload after validation. See [gateway configuration](/fdc-cli/reference/configuration/#gateway).

## External API fallback

External decision and execution are separate policy decisions. Evaluate privacy and caller scope before any external API call. A provider registration alone cannot authorize an external route. Private workloads stay within eligible internal execution. The gateway hands admissible ordered alternatives to control, which applies final admission and authority checks.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway status
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway reload
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway metrics
```
