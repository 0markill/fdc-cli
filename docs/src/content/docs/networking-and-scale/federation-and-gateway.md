---
title: Federation and gateway
description: Choose between loopback client ingress and a standalone gateway for multiple cells.
---

## Embedded or standalone

The integration launcher embeds loopback ingress for one client session. It binds localhost, issues a scoped token and forwards supported protocol requests to the context’s configured HTTPS origin.

The standalone `fdc-gateway` serves HTTPS and consumes a bounded cell directory projection. It uses RFC 8693-style caller delegation to narrow authority to the selected destination, operation and permitted lifetime. It hands work to a control instance, which retains final admission and authority checks.

Home-cell fencing (B1) attaches authoritative ownership permanently to the deployment’s home cell. During a partition, a replica without valid home-cell authority fails closed. A local projection can support route selection while authorization still depends on the home cell.

## Start and check a gateway

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway status
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway metrics
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway reload
```

The wrapper uses an executable-adjacent `fdc-gateway`. You can call that component directly with `serve --config` and `validate --config`. The standalone binary also accepts `--config` for status, metrics and reload. For those verbs, it reads `FDC_GATEWAY_CONFIG` or defaults to `gateway.toml`.

A valid configuration supplies its HTTPS listen and admin addresses, identities, certificate and key paths, directory projection, connection and request budgets and routes. Use distinct admin, ingress and delegation keys. See [configuration](/fdc-cli/reference/configuration/#gateway) for the field names.

The sample [Kubernetes deployment](/fdc-cli/deployment/kubernetes/#deploy-the-gateway) runs gateway replicas behind a Service. `/healthz` checks liveness. `/readyz` checks the routing projection. Multi-replica soak and cross-AZ partition injection remain open qualification items.
