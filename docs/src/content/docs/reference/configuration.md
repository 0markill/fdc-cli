---
title: Configuration
description: Map host, role, client, gateway and relay configuration to their owners.
---

Start with the engine package’s `config/` templates, which are versioned documents. Configure each role’s paths, identifiers, artifact identities, endpoint addresses and resource budgets before starting it.

| Document | Schema | Owner and key settings |
| --- | --- | --- |
| `host.toml` | 1 | Managed supervisor. Role sections `[control]` and `[worker]` set a config path and process `memory_bytes`. The control role can set restart delays. |
| `control.toml` | 2 | Control. Sets `control_node_id`, `[listen]`, `[advertise]`, `[etcd]`, `[network]`, `[sessions]`, `[bootstrap]`, `[logging]`, `[observability]` and `[security]`. |
| `worker.toml` | 2 | Worker. Sets `worker_id`, `[identity]`, `[control]`, `[network]`, `[process]`, `[deployment]`, `[resources]`, `[roles]`, `[storage]`, `[templates]` and security/observability settings. |
| `policy.toml` | 1 | Control policy. Sets `policy_revision_id`, `generation`, `[inference]`, worker pools and dispatch stages. |
| `deployment.toml` | 1 | Control bootstrap deployment. Sets model and tokenizer identity under `[model]` and `[tokenizer]` plus context, concurrency and target pool. |
| `fdcctl.toml` / context `client.toml` | 1 | Operator/client connection. Sets `endpoint` and `[security]`. |
| `integration.toml` | 1 | Client plugin. See the [manifest schema guide](/fdc-cli/integrations/custom-plugins/). |

## Roles and artifact roots

The shipped local development template uses loopback endpoints for etcd (`2379`), native gRPC (`7443`) and OpenAI HTTP (`8080`). `[bootstrap].policy_file` and `[bootstrap].deployment_file` resolve from the control document’s directory. The worker’s `[control].endpoints` specifies its control connection.

Use `[storage].artifact_roots` to name local artifact roots and `artifact_cache_dir` for the worker cache. The package’s `models` root points to `../models` from the worker config. Worker `[resources]` limits CPU and accelerator fractions, memory fraction, memory bytes and storage bytes. The host supervisor separately funds child processes through role `memory_bytes`. Adapt the budgets in both documents for your host.

The [flat CLI deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest) is consumed by `fdc deploy`. Nested bootstrap TOML is consumed by control at startup.

## Context and credentials

| Setting | Meaning |
| --- | --- |
| `~/.fdc/current` | Saved context name. |
| `~/.fdc/contexts/<name>/client.toml` | Operator profile with `schema_version = 1`, `endpoint` and `[security]`. |
| `~/.fdc/contexts/<name>/api-origin` | HTTPS origin for the loopback integration upstream. It contains no path beyond `/`. |
| `~/.fdc/contexts/<name>/api-token` | Upstream credential. On Unix use an owner-only regular file with mode `0600` in a private context directory. |
| `~/.fdc/plugins/<id>/integration.toml` | User-installed integration manifest. |
| `~/.fdc/rollback/<id>.json` | Private journal for integration config restoration. |
| `~/.fdc/publisher.ed25519` | Optional updater trust override and required key file for the signed-bundle verification path in `fdc create`. |
| `~/.fdc/releases/` | Signed release verification and rollback state directory. |
| `~/.fdc/installed/` | Local installed release lookup used by `fdc create`. |

Use development mode for loopback testing. For an authenticated client, `[security].mode = "mtls"` uses `certificate_ref`, `private_key_ref` and `trust_bundle_ref`. Use `file:<relative-path>` for each reference and place the file beneath the profile directory. Use an HTTPS endpoint with the server name in its certificate.

| Environment variable | Reader |
| --- | --- |
| `FDC_JOIN_KEY` | `fdc join` when neither input flag is supplied. |
| `FDC_CONFIG_B64` | `fdc profile import` without `--file`. |
| `FDC_RELEASE_URL` | `fdc update` without `--release-url`. |
| `FDC_GATEWAY_CONFIG` | Standalone gateway admin commands when a config path is omitted. |
| `FDC_MIRROR`, `FDC_VERSION`, `FDC_INSTALL_DIR` | Bootstrap installers. |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_API_KEY`, `FDC_BASE_URL`, `FDC_API_KEY` | Child process variables injected according to the chosen integration manifest. |

## Gateway

The standalone gateway reads `listen`, `admin_url`, `cluster_id`, `gateway_id`, `certificate_pem`, `private_key_pem`, `ca_pem`, `admin_key`, `ingress_key`, `delegation_key`, `directory`, `max_cells`, `max_directory_bytes`, `max_connections`, `max_request_bytes`, `timeout_seconds`, `delegation_ttl_seconds` and `routes`. The admin URL is an HTTPS origin and the route list must be populated.

A route describes its `route_id`, `base_model`, `candidates`, `local_rules`, optional `decision_provider_id` and `local_decision_provider_id`, `on_decision_error`, `affinity`, `max_alternatives` and `enabled`. Validate the finished config before serving. See [federation and gateway](/fdc-cli/networking-and-scale/federation-and-gateway/).

## Relay

Use [self-hosted relay](/fdc-cli/networking-and-scale/self-hosted-relay/#run-the-component) for listener and TLS config. The `[ceilings]` fields are `max_active_circuits`, `max_bootstrap_reservations`, `max_bytes_per_sec`, `per_circuit_buffer_bytes` and `idle_timeout_ms`.

## Performance

Set applicable named enhancements at the top level of the versioned startup documents. For example, put `performance_enhancements = ["alora_effective_prefix_reuse"]` before any tables when opting in to T6.

- `subfloor_prompt_chunks` requires the corresponding control and worker opt-ins and policy `[inference].allow_subfloor_chunks` with a token-gap objective through `target_itl_millis`.
- `cpu_variants` selects packaged worker ISA dispatch at startup. `FDC_GGML_BACKENDS` selects native backends at build time, such as `CPU;BLAS;METAL` on an Apple build with those toolchains.
- Worker-only `owned_group_handoffs` also requires a funded `[network].owned_handoff_bytes` reserve. When this reserve is exhausted, the ordinary copied path remains available.

Use [execution and tuning](/fdc-cli/models/execution-and-tuning/) and the engine’s [performance configuration](https://github.com/0markill/fdc/blob/main/docs/performance-configuration.md) to check the relevant prerequisites and evidence.
