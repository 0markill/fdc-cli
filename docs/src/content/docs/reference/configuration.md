---
title: Configuration
description: Find the file and field that control each host, role, client, gateway, and relay setting.
---

Start from the templates in the engine package’s `config/` folder, and keep the `schema_version` each one comes with.

| File | Schema | What you set here |
| --- | --- | --- |
| `host.toml` | 1 | Which roles to start. In `[control]` and `[worker]`, set the role’s config path and process `memory_bytes`. Set the restart delays for control here too. |
| `control.toml` | 2 | The service that coordinates work. Set `control_node_id`, addresses in `[listen]` and `[advertise]`, the state store in `[etcd]`, and settings in `[network]`, `[sessions]`, `[bootstrap]`, `[logging]`, `[observability]`, and `[security]`. |
| `worker.toml` | 2 | The process that runs models. Set `worker_id`, `[identity]`, the `[control]` connection, `[network]`, `[process]`, `[deployment]`, `[resources]`, `[roles]`, `[storage]`, `[templates]`, `[logging]`, `[security]`, and `[observability]`. |
| `policy.toml` | 1 | How control assigns work. Set `policy_revision_id`, `generation`, `[inference]`, worker pools, and dispatch stages. |
| `deployment.toml` | 1 | The deployment control loads at startup. Set the identities in `[model]` and `[tokenizer]`, plus the context size, concurrency, and target worker pool. |
| `fdcctl.toml` or context `client.toml` | 1 | Where the operator CLI connects and how it authenticates. Set `endpoint` and `[security]`. |
| `integration.toml` | 1 | How FDC launches a client and passes connection settings to it. See the [plugin manifest guide](/fdc-cli/integrations/custom-plugins/). |

## Roles and artifact roots

The shipped templates use loopback for etcd on port `2379`, native gRPC on `7443`, and the OpenAI-compatible HTTP API on `8080`. Start etcd at the address in `control.toml`. Set the worker’s `[control].endpoints` to the addresses where it reaches control.

Control reads `[bootstrap].policy_file` and `[bootstrap].deployment_file` relative to its config directory. Those files tell it what policies and model deployment to load at startup. To add a deployment after startup, pass a [flat deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest) to `fdc deploy`.

A worker uses named directories to find model files. Set them in `[storage].artifact_roots` and set `[storage].artifact_cache_dir` for its local cache. The package’s `models` root points to `../models` relative to the worker config.

The worker’s `[resources]` settings cap its share of CPU, accelerator, and memory, plus its memory and storage in bytes. The host’s role-level `memory_bytes` sets a separate budget for the whole worker process. Size both for your machine.

## Context and credentials

A context is a saved connection to an FDC network. Each command reads its addresses and credentials from the active context.

| Path | What FDC reads or stores |
| --- | --- |
| `~/.fdc/current` | The saved context name. With no selection file, the CLI uses `default`. |
| `~/.fdc/contexts/<name>/client.toml` | The operator connection with `schema_version = 1`, `endpoint`, and `[security]`. |
| `~/.fdc/contexts/<name>/api-origin` | The upstream HTTPS origin for a client launched through FDC. Use the origin alone, such as `https://localhost:8443`, with no path beyond `/`. |
| `~/.fdc/contexts/<name>/api-token` | The credential for that upstream API. On Unix, use an owner-only regular file with mode `0600` in a private context directory. |
| `~/.fdc/plugins/<id>/integration.toml` | An integration you installed for your account. |
| `~/.fdc/rollback/<id>.json` | The private record FDC uses to undo its integration config changes. |
| `~/.fdc/publisher.ed25519` | The optional trusted publisher key for updates. `fdc create` requires it when you install signed components. |
| `~/.fdc/releases/` | Release verification and rollback state. |
| `~/.fdc/installed/` | Where `fdc create` looks for installed release information. |

Use development mode for loopback testing. For an authenticated operator connection, set `[security].mode = "mtls"` so both sides prove their identity. Set `certificate_ref`, `private_key_ref`, and `trust_bundle_ref` to `file:<relative-path>` references, with the files beneath the profile directory. Use an HTTPS endpoint with a hostname in the server’s certificate.

### Environment variables

| Variable | When to use it |
| --- | --- |
| `FDC_JOIN_KEY` | Provide a join key to `fdc join` when you pass neither `--key-file` nor `--stdin`. |
| `FDC_CONFIG_B64` | Pass a base64 profile to `fdc profile import` when you omit `--file`. |
| `FDC_RELEASE_URL` | Set the updater’s download directory when you omit `--release-url`. |
| `FDC_GATEWAY_CONFIG` | Choose the config file for `fdc gateway status`, `metrics`, and `reload`. |
| `FDC_RELAY_CONFIG` | Choose the config file for `fdc relay status`. |
| `FDC_MIRROR`, `FDC_VERSION`, `FDC_INSTALL_DIR` | Set the initial setup installer’s release root, version, and install directory. |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `FDC_BASE_URL`, `FDC_API_KEY` | FDC passes the variables named in your integration manifest to the client it launches. These point the client at the local connection and give it a session credential. |

## Gateway

A gateway gives clients one HTTPS URL for looking up routes across FDC clusters.

| What you’re setting up | Fields |
| --- | --- |
| Addresses and identity | `listen`, `admin_url`, `cluster_id`, `gateway_id`. Use an HTTPS origin for `admin_url`. |
| Certificates and keys | `certificate_pem`, `private_key_pem`, `ca_pem`, `admin_key`, `ingress_key`, `delegation_key`. Use separate keys for administration, incoming traffic, and request delegation. |
| Cluster directory | `directory`, `max_cells`, `max_directory_bytes`. The directory tells the gateway which clusters serve each model or route. |
| Connection and request limits | `max_connections`, `max_request_bytes`, `timeout_seconds`, `delegation_ttl_seconds`. |
| Routing | `routes`. Include at least one route. |

A route has a public `route_id`, a `base_model`, a list of `candidates`, and `local_rules`. These fields are also part of each route:

| Field | What it controls |
| --- | --- |
| `decision_provider_id`, `local_decision_provider_id` | The registered HTTP providers that choose between candidates |
| `on_decision_error` | What happens when that choice fails |
| `affinity` | How long related requests stick to a choice |
| `max_alternatives` | How many options the gateway hands to control |
| `enabled` | Whether the route is on |

Check the config and the files it references before you start the gateway:

```sh
fdc gateway validate --config ./gateway.toml
```

See [how to start and check a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/#start-and-check-a-gateway).

## Relay

The [relay setup guide](/fdc-cli/networking-and-scale/self-hosted-relay/#run-the-component) covers the listener addresses, TLS settings, and `admin_socket`. The `[ceilings]` table limits what the relay carries:

| Field | What it limits |
| --- | --- |
| `max_active_circuits` | Relayed connections open at once |
| `max_bootstrap_reservations` | Slots held for devices that are joining |
| `max_bytes_per_sec` | Bytes per second |
| `per_circuit_buffer_bytes` | Buffer for each connection |
| `idle_timeout_ms` | How long an idle connection stays open |

## Performance

Opt-in features go in `performance_enhancements`, at the top of a worker or control config and before any table. Restart the role to apply a change. A misspelled or repeated name stops it from starting.

Your list replaces the worker’s default, `exact_prefix_reuse`, so keep that name in the list if you still want repeated prompts to be reused. It also needs a block size in `[process]`. This worker config adds prompt reuse across compatible aLoRA adapters:

```toml
performance_enhancements = ["exact_prefix_reuse", "alora_effective_prefix_reuse"]

[process]
runtime_prefix_block_tokens = 64
```

Add `runtime_prefix_block_tokens` to your existing `[process]` table. FDC reuses prompts in whole blocks of this size. The value has to fit within `runtime_context_tokens`.

| Name | Where it goes | What you get | What it needs |
| --- | --- | --- | --- |
| `subfloor_prompt_chunks` | Worker and control | Long prompts are read in smaller pieces, so they interrupt active replies for less time | In the policy’s `[inference]` table, `allow_subfloor_chunks = true` and a `target_itl_millis` goal for the gap between tokens |
| `cpu_variants` | Worker only | The worker picks the packaged build that matches its CPU | Nothing else. The gain depends on your CPU and model, so measure it. |
| `owned_group_handoffs` | Worker only | Less copying when a worker passes data to the next group | Memory set aside in `[network].owned_handoff_bytes`. When that fills up, the worker copies as usual. |

If you build from source, `FDC_GGML_BACKENDS` selects the native backends, such as `CPU;BLAS;METAL` on a Mac with those toolchains.

[Execution and tuning](/fdc-cli/models/execution-and-tuning/) explains when each kind of feature pays off, and the [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) cover the details.
