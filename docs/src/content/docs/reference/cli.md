---
title: CLI reference
description: Syntax and behavior for all 27 top-level FDC commands.
---

Find the FDC command you need to connect a client, run a host, or manage models and jobs. Each entry shows how to use the command and what to expect.

For help from your installed version, run `fdc --help`, `fdc deploy --help`, or `fdc job submit --help`. In the examples, replace values such as `DEPLOYMENT_ID` with your own.

| Option | When to use it |
| --- | --- |
| `--context <name>` | Use a different saved network connection for this command. |
| `--plugin-dir <path>` | Search a directory you specify for integration manifests in place of normal discovery. Repeat it to search more directories. |
| `-h`, `--help` | Show usage for the command you’re on. |
| `-V`, `--version` | Show the installed CLI version. |

## fdc create

Start the control and worker roles for a local FDC network.

```sh
fdc create --model /path/to/my-model.gguf
```

With `--model`, FDC sets up credentials, etcd, control, and a worker on this machine, then serves the file under its own name. Here that's `my-model`. Everything listens on loopback. Leave the command running while you use the network.

To choose the addresses, roles, or limits yourself, start from a host file:

```sh
fdc create --config ./config/host.toml
```

A host file brings its own settings, so run [fdc deploy](#fdc-deploy) to add models after it starts. With `--config`, set up a relay in the role files and leave `--relay` at `off`.

For signed components, pass `--bundle-dir` for a local bundle or `--release-url` for a release download directory. Use `--offline` to stay with local sources. FDC checks the bundle against the trusted key in `~/.fdc/publisher.ed25519`.

## fdc join

Use a join key to request access to an FDC network as a client, a worker, or both.

:::note
Redeems a join key over SPKI-pinned TLS, persists role credentials, and bootstraps the active context so `fdc run` works immediately.
:::

```sh
fdc join --key-file ./join-key.txt --role client
```

Use `--key-file` to read a saved key or `--stdin` to read a line from standard input. With neither flag, FDC reads `FDC_JOIN_KEY`. The `--role` choices are `client`, `worker`, and `client+worker`. The default is `client`.

## fdc apply

Check a host configuration and start the roles listed in it.

```sh
fdc apply ./config/host.toml --dry-run
```

Use `--dry-run` to preview the roles. A host config with both roles prints `Would start control, worker`. Leave out the flag to run them.

## fdc init

Choose a client integration and preview how FDC will launch it.

```sh
fdc init --integration codex
```

The example prints the session setup and the launch command. Use `--integration` when you know the integration ID or `--category` to narrow the choices. Without an integration ID, FDC prompts in a terminal and lists matches when standard input isn’t interactive.

To save settings for a supported client, add `--write-config`, the public name with `--model`, and a nonzero local `--port`. Reuse that port with [fdc run](#fdc-run). See [client integrations](/fdc-cli/integrations/).

## fdc status

See which network you’re using, how many workers are connected, and which deployments are ready.

```sh
fdc status
```

Look for `Connected workers` and the number of `ready groups` next to each deployment. This command uses your active context by default.

## fdc doctor

Check your local client settings and optionally send a test request.

```sh
fdc doctor --integration codex --live --model my-model
```

Choose the client with `--integration`. Add `--live` to send a request to the public model name you give with `--model`. Set up the API origin and credentials first. If the test succeeds, FDC prints `Streaming tool call received`. Without `--live`, FDC just checks the local setup. See [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/).

## fdc context

List, switch, or remove saved network connections.

```sh
fdc context list
fdc context use local
fdc context show
```

If you have a context named `local`, these commands list your options, select it, and print its name. Use `fdc context remove staging` to remove the saved operator connection named `staging` when it’s inactive. For a one-off switch, pass the global `--context` option.

## fdc invite

Create and manage time-limited keys for devices joining your network.

:::note
Creates, lists, inspects, and revokes durable join-key invites via `EnrollmentControl`.
:::

```sh
fdc invite create --ttl 3600 --max-uses 1 --approve-nodes --pool local --library shared
fdc invite list
fdc invite inspect INVITE_ID
fdc invite revoke INVITE_ID --revoke-devices
```

`--ttl` is the lifetime in seconds and `--max-uses` caps how many times the key can be used. `--approve-nodes` requests approval for workers joining with the key. Repeat `--pool` or `--library` for each allowed worker pool or library. Add `--revoke-devices` when revocation should also remove access for devices that used the key. See [networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/).

## fdc devices

Find workers on the network and look up a device by ID.

```sh
fdc devices list
fdc devices inspect DEVICE_ID
```

List shows the worker inventory for your current context. Copy the ID of a worker to inspect its record.

:::note
Approves pending workers (`ApproveWorker`) and revokes enrolled principals (`RevokePrincipal`) atomically.
:::

## fdc host

Start a managed host, check its workers, or give a worker time to finish requests before maintenance.

```sh
fdc host preview --compare
fdc host start --config ./config/host.toml
```

Preview prints the number of available logical processors. `--compare` asks for a backend comparison, which needs measured worker reports. Start reads the file you provide with `--config` and runs its roles.

From another terminal, run `fdc host status` to see workers. To drain one before stopping its service, copy its ID and give it a grace period in milliseconds.

```sh
fdc host drain WORKER_ID --deadline-millis 30000
```

:::note
`fdc host stop` drains and stops the managed host via supervisor IPC; `fdc host limits` applies `--max-memory-bytes` / `--max-storage-bytes` against the host storage/memory ledger.
:::

## fdc relay

Run your own relay so devices can connect when firewalls block a direct path.

```sh
fdc relay serve --config ./relay.toml
```

`--config` points to the relay’s addresses, TLS files, and limits. The CLI looks for `fdc-relay` beside its own executable. If your relay is installed elsewhere, run the binary directly. See [self-hosted relay setup](/fdc-cli/networking-and-scale/self-hosted-relay/).

:::note
Queries the owner-only `0o600` local `admin_socket` (`FDC_RELAY_CONFIG` or `fdc-relay status --config PATH`), reporting `serving`, `disabled`, or `configured_unreachable`.
:::

## fdc discover

Search local GGUF files, catalog feeds, and connected deployments for models.

```sh
fdc discover --local-only --root ./models
fdc discover --local-only --root ./models inspect model.gguf --explain
```

The first command lists files in the named root. The second narrows the results to `model.gguf`, if present. Add `--explain` to see whether the result confirms how the model can run. A local match alone can’t tell you what a worker can run.

- Repeat `--root` to search additional directories. The default is `~/.fdc/models`.
- Use `--refresh` to revalidate catalog feeds. Use `--offline` to skip network access and use available cached data. Use `--local-only` to search local files without catalog caches.
- Uses live `ClientDiscovery` (`GetClientCatalog` / `PreviewModel`) with `--for` workload purpose and `--context-length` overrides.

## fdc catalog

Manage the named HTTPS feeds FDC can search for models.

```sh
fdc catalog add team https://catalog.example.org/models.json
fdc catalog list
fdc catalog refresh
```

Replace the example URL with your feed. FDC saves it under the name `team`, then lists the saved names and refreshes their cached contents. Use `fdc catalog remove team` to remove that feed.

## fdc models

List the model deployments your current connection can see.

```sh
fdc models
```

The listing shows each deployment ID, its creation revision, and its ready group count.

## fdc deploy

Make a model available on your network using a file that describes its exact contents.

```sh
fdc deploy --manifest ./model.toml --model ./model.gguf
```

Use `--manifest` for the flat TOML deployment file. `--model` supplies the model’s location. In the example, `./model.gguf` refers to the file inside the worker’s `models` root. If you supply `--model`, you can repeat `--mirror` for other locations of the same file. Set `--context-length` in tokens to override the manifest’s context length.

Run `fdc status` afterward to check when workers are ready. See [manifest fields and source formats](/fdc-cli/models/deploying-models/).

## fdc undeploy

Stop accepting new requests for a deployment, let admitted work finish, then remove the deployment.

```sh
fdc undeploy DEPLOYMENT_ID --deadline-millis 30000
```

Copy the ID from `fdc models`. Set `--deadline-millis` to give admitted requests time to finish. FDC deletes the deployment record after the drain succeeds.

## fdc adapter

Register and load adapters that change a base model’s behavior, or use optional tools to work with adapter files offline.

Once you’ve registered an adapter, tell your cluster to load it for the base deployment. Then check the adapter record.

```sh
fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_ID
fdc adapter inspect ADAPTER_ID
```

`--base` identifies the base deployment. Pass at least one `--adapter` and repeat the flag to specify the full set. When you deactivate a set, pass its activation revision in `--revision`.

| Task | Command |
| --- | --- |
| Register a file | `fdc adapter register ADAPTER_ID --base DEPLOYMENT_ID --revision adapter-r1 --digest-algorithm sha256 --digest ADAPTER_SHA256 --byte-length ADAPTER_BYTES --source models:adapters/adapter.gguf` |
| List registered adapters | `fdc adapter list` |
| Deactivate a set | `fdc adapter deactivate --base DEPLOYMENT_ID --adapter ADAPTER_ID --revision ACTIVATION_REVISION` |
| Replace an adapter | `fdc adapter replace ADAPTER_ID --expected-revision RECORD_REVISION --revision adapter-r2 --digest-algorithm sha256 --digest NEW_SHA256 --byte-length NEW_BYTES --source models:adapters/adapter-r2.gguf` |
| Drain or remove an adapter | Run `fdc adapter drain ADAPTER_ID --deadline-millis 30000` to wait for workers to release it. Then use `fdc adapter remove ADAPTER_ID`. |
| Work with files offline | Use `fdc adapter convert`, `modify`, `merge`, `transfer`, or `evaluate`. The command forwards your arguments to its optional toolkit executable beside the CLI. |

When registering or replacing a file, give the file’s revision, size, and digest. `--digest-algorithm` accepts `sha256` or `blake3`. Repeat `--source ROOT:PATH` to list places workers can read the file. For replacement, `--expected-revision` checks that the record hasn’t changed since you inspected it.

When registering, repeat `--label KEY=VALUE` or `--annotation KEY=TEXT` for metadata. To identify the original base of a quantized model, supply all three of `--base-model-revision`, `--base-model-digest-algorithm`, and `--base-model-digest`. If you’re checking the vocabulary, supply `--expected-vocabulary-digest-algorithm` and `--expected-vocabulary-digest` together.

:::note
`fdc adapter sync ./adapters.toml` validates manifests and registers missing adapters. `--prune`, `fdc adapter warm ADAPTER_ID`, and `--as` on activation fail closed until control-side revisioned listing/delete, `WarmHints`, and atomic alias binding are wired.
:::

See [adapter lifecycle](/fdc-cli/adapters-and-routing/adapter-lifecycle/) and [offline toolkit commands](/fdc-cli/adapters-and-routing/adapter-toolkit/).

## fdc route

Manage rules that tell the gateway which models can handle a request.

:::note
Manages durable, revisioned routes against the gateway's HMAC-authenticated `/v1/admin/*` API (survives reload and restart; `preview` makes zero decision-provider calls).
:::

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

`--config` points to the rules you want to add or update. For a saved rule, use its route ID. See [adapter routing](/fdc-cli/adapters-and-routing/mixture-of-loras/).

## fdc gateway

Check and run the optional HTTPS service that helps clients choose a route across FDC clusters.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
```

Pass `--config` to select the file. Validate prints `valid` when the config and its referenced files pass. Serve prints the listen address and stays running.

From another terminal, use `fdc gateway status` to check readiness, `fdc gateway metrics` to read metrics, or `fdc gateway reload` to refresh the cluster directory from disk. Restart the gateway to apply changes to `gateway.toml` itself. These commands use `FDC_GATEWAY_CONFIG` when set, or `gateway.toml` otherwise. The wrapper looks for `fdc-gateway` beside the CLI. See [gateway setup](/fdc-cli/networking-and-scale/federation-and-gateway/).

## fdc provider

Register or inspect services that can choose a route or run a model request for the gateway.

:::note
Registers, lists, inspects, tests, and removes decision/execution providers in the gateway's durable admin catalog without exposing raw secrets.
:::

```sh
fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

`--config` points to the provider settings. Choose `--purpose decision` to let the provider help select a route, `--purpose execution` to let it run a request, or `--purpose both` for both jobs. Your routing and privacy policy still controls when a request can leave your cluster.

## fdc integrations

Find client integrations, inspect the way they connect, and manage the ones you install.

```sh
fdc integrations detect --category harness
fdc integrations inspect codex
```

Detect shows matching integrations with clients available on your machine. Inspect shows the named integration’s protocol and the config fields it manages.

- Use `fdc integrations list` to list known integrations. Both list and detect accept `--category` if you only want one category.
- Use `fdc integrations install ./my-plugin` or `fdc integrations update ./my-plugin/integration.toml` to install or update a plugin. Both accept a manifest or its directory. Use `fdc integrations remove my-plugin` to remove an installed plugin.
- `fdc integrations configure` accepts the same `--integration`, `--category`, `--write-config`, `--model`, and `--port` options as [fdc init](#fdc-init).
- Use `fdc integrations rollback codex` to undo the recorded settings change. Rollback checks that the managed fields still match what FDC wrote.

## fdc run

Launch a client with a temporary local connection to the FDC API in your active context.

```sh
fdc run codex
```

FDC starts the named client with the connection settings for that session. Set up the context’s HTTPS origin and token first. To choose the executable or pass arguments yourself, put the full command after `--`. Use `--integration` to choose a plugin explicitly, for example when you run a script through an SDK.

```sh
fdc run --integration openai-sdk -- python3 ./example.py
```

Use `--port` to pick a local port, such as one you saved with `fdc init`. If you omit it, the HTTP launcher uses an available port. Use `fdc run mcp-stdio` to start the built-in MCP server on standard input and output. See [integration setup](/fdc-cli/integrations/).

## fdc job

Submit work in the background, follow it, and collect the result when it finishes.

```sh
fdc job list
fdc job watch JOB_ID
fdc job result JOB_ID --output-file ./result.json
```

Use the ID printed by submission. Watch follows a job to its final state, and `--output-file` picks where to save the result. Use `fdc job cancel JOB_ID` to request cancellation.

To submit, use the deployment ID and creation revision printed by `fdc models`, two absolute Unix timestamps in milliseconds, and a fresh UUIDv7 for a new operation.

```sh
fdc job submit --operation-id OPERATION_ID --deployment DEPLOYMENT_ID \
  --created-revision CREATED_REVISION --deadline DEADLINE_UNIX_MS \
  --retain RETAIN_UNTIL_UNIX_MS --input-file ./input.json --private
```

`--created-revision` ties the job to that exact deployment. `--deadline` sets when the job is due and `--retain` sets how long FDC keeps the result. `--input-file` points to your JSON request. Jobs are private by default. Use `--allow-external-fallback` in place of `--private` if your policy allows this job to use an external provider. See [deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/).

## fdc session

Save a model’s working state and return to it later.

```sh
fdc session list
fdc session inspect SESSION_ID
fdc session save SESSION_ID --request REQUEST_ID
fdc session restore SESSION_ID
```

Pick the session from the list and use `--request` to point to an existing request. Use the same context and credentials when you restore. Run `fdc session remove SESSION_ID` when you no longer need the saved state.

:::note
Atomically forks a subject-scoped saved session (`ClusterControl/ForkSession`) keeping shared checkpoint blobs alive until both source and child are erased.
:::

## fdc token

Create, list, or revoke access tokens for your network.

:::note
Creates, lists, and revokes scoped API bearer tokens for control's authenticated `api_https` listener.
:::

```sh
fdc token create --ttl 3600
fdc token list
fdc token revoke TOKEN_ID
```

`--ttl` gives the token’s lifetime in seconds. See [credential storage and release trust](/fdc-cli/workloads-and-security/security-and-auth/).

## fdc profile

Copy the settings for a saved operator connection to a new context or another machine.

```sh
fdc --context local profile export > local-profile.toml
fdc --context laptop profile import --file ./local-profile.toml
```

Export prints the profile, which the example saves to a file. Import validates that file and creates the `laptop` context. It refuses to overwrite an existing client config. Use `--base64` on export if you need an encoded copy. Without `--file`, import reads that encoded value from `FDC_CONFIG_B64`. Set up any referenced credential files on the destination. See [contexts and profiles](/fdc-cli/networking-and-scale/contexts-and-profiles/).

## fdc update

Check for a signed release or install an update to the CLI and selected components.

```sh
fdc update --check
```

FDC verifies the signed manifest and reports the current and available versions. To preview the files it would install, use `--dry-run`. Run `fdc update` to install.

| Flag | When to use it |
| --- | --- |
| `--check` | Read and verify the manifest and check versions. This takes precedence over `--dry-run` if you pass both. |
| `--dry-run` | Verify the manifest and see the install directory and selected archives before changing files. |
| `--version <vX.Y.Z>` | Choose a release tag such as `v0.4.0`. |
| `--components <list>` | Include available components, such as `gateway,relay,host,adapter-tools`, separated by commas. |
| `--release-url <url>` | Use a particular release download directory. The environment fallback is `FDC_RELEASE_URL`. |
| `--bundle-dir <path>` | Use a local bundle with a matching signed manifest and archives. FDC skips remote release lookup. |
| `--publisher-key <path>` | Use a trusted Ed25519 public key you supply, in 32 raw bytes or 64 hexadecimal characters. |
| `--allow-downgrade` | Allow a release older than the recorded version. |
| `--force` | Override the package-manager or same-version safeguard. |

See [downloads and verification](/fdc-cli/releases/downloads/) for package-manager updates and Windows ZIP installs.
