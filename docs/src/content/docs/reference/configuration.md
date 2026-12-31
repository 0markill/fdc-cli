---
title: Configuration
description: Map host, role, client, gateway and relay configuration to their owners.
---

Start with the engine package’s `config/` templates when you set up an FDC host. Use this reference to find the file that controls each setting, from your worker’s model directory to the address your CLI connects to.

Keep the schema version supplied with each template. It tells the process how to read the file.

| File | Schema | What you set here |
| --- | --- | --- |
| `host.toml` | 1 | Which roles to start. In `[control]` and `[worker]`, set the role’s config path and process `memory_bytes`. You can also set restart delays for control. |
| `control.toml` | 2 | The service that coordinates work. Set `control_node_id`, addresses in `[listen]` and `[advertise]`, the state store in `[etcd]`, and settings in `[network]`, `[sessions]`, `[bootstrap]`, `[logging]`, `[observability]`, and `[security]`. |
| `worker.toml` | 2 | The process that runs models. Set `worker_id`, `[identity]`, the `[control]` connection, `[network]`, `[process]`, `[deployment]`, `[resources]`, `[roles]`, `[storage]`, `[templates]`, `[logging]`, `[security]`, and `[observability]`. |
| `policy.toml` | 1 | How control can assign work. Set `policy_revision_id`, `generation`, `[inference]`, worker pools, and dispatch stages. |
| `deployment.toml` | 1 | The deployment control loads at startup. Set the identities in `[model]` and `[tokenizer]`, plus the context size, concurrency, and target worker pool. |
| `fdcctl.toml` or context `client.toml` | 1 | Where the operator CLI connects and how it authenticates. Set `endpoint` and `[security]`. |
| `integration.toml` | 1 | How FDC launches a client and passes connection settings to it. See the [plugin manifest guide](/fdc-cli/integrations/custom-plugins/). |

## Roles and artifact roots

For a local trial, the shipped templates use loopback for etcd on port `2379`, native gRPC on `7443`, and the OpenAI-compatible HTTP API on `8080`. Start etcd at the address in `control.toml`. Set the worker’s `[control].endpoints` to the addresses it can use to reach control.

Control reads `[bootstrap].policy_file` and `[bootstrap].deployment_file` relative to its config directory. Those files tell it what policies and model deployment to load at startup. To add a deployment after startup, pass a [flat deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest) to `fdc deploy`.

A worker uses named directories to find model files. Set them in `[storage].artifact_roots` and set `[storage].artifact_cache_dir` for its local cache. The package’s `models` root points to `../models` relative to the worker config.

The worker’s `[resources]` settings limit the shares of CPU, accelerator, and memory it can use, plus its memory and storage in bytes. The host’s role-level `memory_bytes` gives the whole child process a memory budget. Check both when you configure a worker for your machine.

## Context and credentials

A context is a saved connection to an FDC network. When you run a command, FDC reads the active context and looks there for the addresses and credentials it needs.

| Path | What FDC reads or stores |
| --- | --- |
| `~/.fdc/current` | The saved context name. With no selection file, the CLI uses `default`. |
| `~/.fdc/contexts/<name>/client.toml` | The operator connection with `schema_version = 1`, `endpoint`, and `[security]`. |
| `~/.fdc/contexts/<name>/api-origin` | The upstream HTTPS origin for a client launched through FDC. Use the origin alone, such as `https://localhost:8443`, with no path beyond `/`. |
| `~/.fdc/contexts/<name>/api-token` | The credential for that upstream API. On Unix, use an owner-only regular file with mode `0600` in a private context directory. |
| `~/.fdc/plugins/<id>/integration.toml` | An integration you installed for your account. |
| `~/.fdc/rollback/<id>.json` | The private record FDC uses to undo its integration config changes. |
| `~/.fdc/publisher.ed25519` | The optional trusted publisher key for updates. The signed-component verification path in `fdc create` requires this file. |
| `~/.fdc/releases/` | Release verification and rollback state. |
| `~/.fdc/installed/` | Where `fdc create` looks for installed release information. |

Use development mode for loopback testing. For an authenticated operator connection, set `[security].mode = "mtls"` so both sides prove their identity. Set `certificate_ref`, `private_key_ref`, and `trust_bundle_ref` to `file:<relative-path>` references, with the files beneath the profile directory. Use an HTTPS endpoint with a hostname in the server’s certificate.

### Environment variables

| Variable | When to use it |
| --- | --- |
| `FDC_JOIN_KEY` | Provide a join key to `fdc join` when you pass neither `--key-file` nor `--stdin`. |
| `FDC_CONFIG_B64` | Pass a base64 profile to `fdc profile import` when you omit `--file`. |
| `FDC_RELEASE_URL` | Set the updater’s download directory when you omit `--release-url`. |
| `FDC_GATEWAY_CONFIG` | Choose a config file for standalone gateway admin commands when you omit the path. |
| `FDC_MIRROR`, `FDC_VERSION`, `FDC_INSTALL_DIR` | Set the initial setup installer’s release root, version, and install directory. |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `FDC_BASE_URL`, `FDC_API_KEY` | FDC passes the variables named in your integration manifest to the client it launches. These point the client at the local connection and give it a session credential. |

## Gateway

Use a gateway to give clients one HTTPS URL for looking up routes across FDC clusters. In the gateway config, group your settings by what the gateway needs to do.

| What you’re setting up | Fields |
| --- | --- |
| Addresses and identity | `listen`, `admin_url`, `cluster_id`, `gateway_id`. Use an HTTPS origin for `admin_url`. |
| Certificates and keys | `certificate_pem`, `private_key_pem`, `ca_pem`, `admin_key`, `ingress_key`, `delegation_key`. Use separate keys for administration, incoming traffic, and request delegation. |
| Cluster directory | `directory`, `max_cells`, `max_directory_bytes`. The directory tells the gateway which clusters can serve each model or route. |
| Connection and request limits | `max_connections`, `max_request_bytes`, `timeout_seconds`, `delegation_ttl_seconds`. |
| Routing | `routes`. Include at least one route. |

A route has a public `route_id`, a `base_model`, a list of `candidates`, and `local_rules`. The route schema includes `decision_provider_id` and `local_decision_provider_id` for optional providers, and `on_decision_error` for the policy when a decision fails. Provider registration is coming in a future release. Leave both provider IDs unset in the standalone gateway. Use `affinity` to control how long related requests stick to a choice, `max_alternatives` to limit the options handed to control, and `enabled` to switch the route on or off.

Check the file before starting the gateway. FDC validates the config and its referenced files.

```sh
fdc gateway validate --config ./gateway.toml
```

See [how to start and check a gateway](/fdc-cli/networking-and-scale/federation-and-gateway/#start-and-check-a-gateway).

## Relay

A relay gives devices behind firewalls a reachable place to connect. Use the [relay setup guide](/fdc-cli/networking-and-scale/self-hosted-relay/#run-the-component) for the listener addresses and TLS settings.

Use `[ceilings]` to set what the relay can carry. Set `max_active_circuits` for open relayed connections and `max_bootstrap_reservations` for device enrollment reservations. Set `max_bytes_per_sec` for the byte rate, `per_circuit_buffer_bytes` for each connection’s buffer, and `idle_timeout_ms` for how long an idle connection can stay open.

## Performance

Preview features go in the top-level `performance_enhancements` list of the startup config. Put the list before any TOML tables. For example, to try fast prompt reuse with compatible adapters, add:

```toml
performance_enhancements = ["alora_effective_prefix_reuse"]
```

- `subfloor_prompt_chunks` lets compatible workers read prompts in smaller chunks. Opt in on both control and worker. In the policy, set `[inference].allow_subfloor_chunks` and use `target_itl_millis` to set the target gap between reply tokens.
- `cpu_variants` lets a worker select a compatible packaged build for its CPU at startup. If you’re building from source, use `FDC_GGML_BACKENDS` to select native backends. For example, use `CPU;BLAS;METAL` on an Apple build with those toolchains.
- `owned_group_handoffs` lets a worker pass some data between groups without making a copy. Enable it in worker config and set aside memory in `[network].owned_handoff_bytes`. If that space fills up, the worker can still pass the data by copying it.

For prerequisites and more examples, see [execution and tuning](/fdc-cli/models/execution-and-tuning/) and the [engine performance settings](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md).
