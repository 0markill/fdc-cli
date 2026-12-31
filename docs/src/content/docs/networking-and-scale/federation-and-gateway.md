---
title: Federation and gateway
description: Give a team one HTTPS address for models served by one or more FDC clusters.
---

Run a standalone gateway when you want to give your team one HTTPS address for its models. The gateway can send requests to different FDC clusters, while each cluster decides which requests it can serve.

## Embedded or standalone

When you launch an integration, FDC can start a small server on localhost for that client session. It gives the client a token for the session and forwards supported requests to the HTTPS address set in your context.

The standalone `fdc-gateway` listens on HTTPS and uses a directory of clusters and routes to pick a destination. It sends a short-lived, single-request token that grants access only to the chosen destination and operation. The destination's control service makes the final decision about whether to accept the request.

Each deployment has a home cluster that owns it. If clusters lose contact, a gateway can still look up a route in its local directory. A cluster can accept work for the deployment only while it has valid authority from the home cluster.

## Start and check a gateway

Set up `gateway.toml` with the HTTPS listen address, admin URL, cluster and gateway IDs, and TLS certificate and key paths. Add the cluster directory, connection and request limits, and the routes your team will use. Use separate keys for administration, incoming requests, and the tokens sent to cluster controls. See the [gateway config reference](/fdc-cli/reference/configuration/#gateway) for the field names.

Check the config first. Validation prints `valid` on success. When the server starts, it prints the address it's listening on.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
```

From another terminal, check readiness and view the gateway's counters. After validating any config changes, ask the running gateway to reload.

```sh
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway status
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway metrics
FDC_GATEWAY_CONFIG=./gateway.toml fdc gateway reload
```

The wrapper looks for `fdc-gateway` beside the running `fdc` executable. You can call that binary directly with `serve --config` or `validate --config`. The standalone binary also accepts `--config` for `status`, `metrics`, and `reload`. Without an explicit path, those commands use `FDC_GATEWAY_CONFIG` or look for `gateway.toml` in the current directory.

The [Kubernetes deployment](/fdc-cli/deployment/kubernetes/#deploy-the-gateway) runs gateway replicas behind one Service. Use `/healthz` to check that the process is up and `/readyz` to check whether its routing directory is ready.
