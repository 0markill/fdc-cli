---
title: CLI reference
description: Syntax and behavior for every top-level FDC command.
---

Add `--help` to any command, such as `fdc deploy --help`, to see the flags in your installed version. In the examples, replace values such as `DEPLOYMENT_ID` with your own.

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

With `--model`, FDC sets up credentials, etcd, control, and a worker on this machine, then serves the file under its own name. Here that's `my-model`. Everything listens on loopback, so only this machine can reach it. Leave the command running while you use the network.

FDC writes the config files to `~/.fdc/hosts/default/`, or to a folder named after your `--context`. To change a setting, stop the command, edit `worker.toml`, `control.toml`, or `policy.toml` there, and run it again.

A new host is ready for more machines. Its worker pool takes any approved worker with the label `pool = "local"`, which [fdc join](#fdc-join) gives each new worker, and requests go to the copy with the least work waiting (`strategy = "least_predicted_work"`). FDC doesn't change the files of a host you already have.

To let other machines on your LAN join, use `--lan`:

```sh
fdc create --lan
```

Control then listens on your network, with no addresses to set. Its certificate covers a stable name, `fdc-c-<control-uuid>.local`, and it announces itself over IPv4 and IPv6 mDNS as `_fdc-control._tcp.local`. It listens on `[::]` for both IPv6 and IPv4, or on `0.0.0.0` if this machine has only IPv4 or can't serve both from one listener. It also creates `peer-ca-cert.pem`, a separate CA for data connections between machines. mDNS only helps devices find control. Each one still needs a [join key](#fdc-invite). See [how to set up a LAN](/fdc-cli/networking-and-scale/networks-and-join-keys/#create-a-cell).

| Flag | When to use it |
| --- | --- |
| `--lan` | Let machines on your LAN find and join this network. |
| `--mdns` | Another name for `--lan`. |
| `--interface <name>` | With `--lan`, use only this network interface, such as `en0`. Repeat it to add more. |

Managed `fdc create` needs Linux or macOS. Private credential storage for it isn't implemented on Windows yet.

To choose the addresses, roles, or limits yourself, start from a host file:

```sh
fdc create --config ./config/host.toml
```

A host file brings its own settings, so run [fdc deploy](#fdc-deploy) to add models after it starts.

`--relay` sets how the generated host reaches other devices: `off` (the default), `prefer-direct`, `relay`, or `strict-relay`. With `--config`, leave it at `off` and set up the relay in the host's role files. See [what each choice does](/fdc-cli/networking-and-scale/self-hosted-relay/).

For signed components, pass `--bundle-dir` for a local bundle or `--release-url` for a release download directory. Use `--offline` to stay with local sources. FDC checks the bundle against the trusted key in `~/.fdc/publisher.ed25519`.

`--backends` chooses which GPU support to add when FDC installs the host. Use `auto` (the default) to match this machine, `none` or `cpu` to add nothing, or a comma-separated list of names such as `cuda`.

## fdc join

Use a join key to connect this device to an FDC network as a client, a worker, or both.

```sh
fdc join --lan --key-file ./join-key.txt --role client+worker
```

With `--lan`, FDC looks up control's `.local` name over mDNS. It connects only on the bootstrap port from the join key, `7447`, and checks the server's TLS key against the fingerprint pinned in the key. The join key is what establishes trust, and mDNS only supplies an address. Without `--lan`, FDC connects to the address written in the key.

| Flag | When to use it |
| --- | --- |
| `--lan` | Find control on your LAN over mDNS. |
| `--mdns` | Another name for `--lan`. |
| `--interface <name>` | With `--lan`, use only this network interface. Repeat it to add more. |
| `--key-file <path>` | Read a saved key. |
| `--stdin` | Read the key as one line from standard input. With neither this nor `--key-file`, FDC reads `FDC_JOIN_KEY`. |
| `--role <role>` | Join as a `client` (the default), `worker`, or `client+worker`. The key must grant the role you ask for. |

`fdc join` needs Linux or macOS. Private credential storage for it isn't implemented on Windows yet.

FDC saves the connection and its credentials in your active context, which has to be empty. To keep an existing connection, name a new context with `--context`. A client is ready for [fdc run](#fdc-run) as soon as it joins. With `--lan`, the saved [`client.toml`](/fdc-cli/reference/configuration/#operator-cli) uses `schema_version = 2` with mDNS discovery, so the client follows control to a new IP address without joining again.

With `worker` or `client+worker`, FDC also writes a host file that runs just a worker, in `~/.fdc/hosts/default/` or a folder named after your context. The worker has its own ID and the label `pool = "local"`, and it connects to your control with the certificates it got when it joined. The output shows where the file is, and says `(worker approval pending)` if an operator has to approve the worker first.

```sh
fdc join --lan --key-file ./join-key.txt --role worker
fdc host start --config ~/.fdc/hosts/default/host.toml
```

With `--lan`, the worker finds control over mDNS and picks its own address, so there's nothing to edit. Without it, the generated addresses only work on this machine. Before you start that worker on a separate machine, [set addresses the other machines can reach](/fdc-cli/networking-and-scale/networks-and-join-keys/#set-the-workers-address-yourself). If that folder already exists, FDC leaves it as it is and says so. The device has still joined.

## fdc advise

See what to change as your cluster grows or its traffic shifts.

```sh
fdc advise
fdc advise --deployment my-model --watch
```

FDC looks at measured traffic, what your workers can do, and each deployment's current settings. It can suggest adding copies, switching the dispatch strategy once several groups are ready, or adding a performance feature that fits your traffic. With nothing to suggest, it prints `No current recommendations.` You need operator access to the network.

Each suggestion shows:

- its ID, and the policy revision it was based on
- what FDC measured, and whether that evidence is `complete`, `partial`, or `evidence_unavailable`
- anything in the way, such as too few ready groups
- what to do, with the exact config lines or update
- how you can apply it

| Shown as | How to apply it |
| --- | --- |
| `live_policy_update` | Use `--apply`. The cluster keeps running. |
| `config_restart_required` | Edit the config file it names, then restart that role. |
| `suggest_only` | Follow the guidance. There's nothing for FDC to apply. |

To apply a live update, preview it with `--dry-run` first:

```sh
fdc advise --apply --id RECOMMENDATION_ID --dry-run
fdc advise --apply --id RECOMMENDATION_ID
```

FDC makes that one capacity or policy change and prints `Applied` with the ID. If the deployment has changed since the advice was given, control refuses the update. Run `fdc advise` again for a fresh suggestion.

| Flag | When to use it |
| --- | --- |
| `--deployment <ID or name>` | See advice for one deployment, by ID or public model name. |
| `--json` | Get the same details as JSON for a script. You can't combine it with `--apply`. |
| `--watch` | Keep running and print new advice as machines join or traffic changes. It works with `--deployment` and `--json`. |
| `--id <ID>` | Pick one suggestion. |
| `--apply` | Make one live change. You can leave out `--id` when there's only one live suggestion. |
| `--dry-run` | With `--apply`, show the exact update without sending it. |

To let FDC test changes itself, within limits you set, see [how to test a change on live traffic](/fdc-cli/models/execution-and-tuning/#let-fdc-test-a-change-on-live-traffic).

## fdc apply

Check a host configuration and start the roles listed in it.

```sh
fdc apply ./config/host.toml --dry-run
```

`--dry-run` checks the file and lists its roles without starting them. A host config with both roles prints `Would start control, worker`. Leave out the flag to run them.

## fdc init

Choose a client integration and see how FDC will launch it.

```sh
fdc init --integration codex
```

The example prints the session setup and the launch command. Use `--integration` when you know the integration ID or `--category` to narrow the choices. Without an integration ID, FDC prompts in a terminal and lists matches when standard input isn’t interactive.

To save settings for a supported client, add `--write-config`, the public name with `--model`, and a nonzero local `--port`. Reuse that port with [fdc run](#fdc-run). In a terminal, FDC shows you the change and asks before it writes. Add `--yes` to skip the question. See [client integrations](/fdc-cli/integrations/).

## fdc status

See which network you’re using, how many workers are connected, and which deployments are ready.

```sh
fdc status
fdc status --watch
```

Look for `Active worker sessions` and the number of `ready groups` next to each deployment. If something is holding a deployment back, it’s listed after `blockers`. This command uses your active context by default.

| Flag | When to use it |
| --- | --- |
| `--watch` | Keep refreshing until you press Ctrl-C. |
| `--interval <seconds>` | Change how long `--watch` waits between snapshots. The default is 5. |
| `--json` | Print one JSON object per snapshot, for scripts. |

Each snapshot takes at most 10 seconds. If part of the cluster doesn’t answer in time, FDC shows what it has and marks the listing `incomplete`. `Measured links` always reads `unavailable` in this version.

## fdc doctor

Check your local client settings and optionally send a test request.

```sh
fdc doctor --integration codex --live --model my-model
```

Choose the client with `--integration`. Add `--live` to send a request to the public model name you give with `--model`. Set up the API origin and credentials first. If the test succeeds, FDC prints `Streaming tool call received`. Without `--live`, FDC just checks the local setup. See [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/).

To check GPU support on this machine instead, run `fdc doctor --backends`. It lists the GPUs and drivers FDC finds, the backends you've installed, and any test results it has saved.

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

```sh
fdc invite create --ttl 3600 --max-uses 1 --role worker --approve-nodes --pool local --library shared
fdc invite list
fdc invite inspect INVITE_ID
fdc invite revoke INVITE_ID --revoke-devices
```

Create prints the join key once, so save it then. `--ttl` is the lifetime in seconds and `--max-uses` caps how many times the key works. `--role` sets what the key grants: `client` (the default), `worker`, or `client+worker`. Repeat `--pool` or `--library` for each allowed worker pool or library.

A single-use worker key enrolls its worker right away. Add `--approve-nodes` to approve that worker yourself. Worker keys that allow more than one use always wait for approval.

Revoking a key stops new devices from joining with it. Add `--revoke-devices` to cut off the devices that already did. See [networks and join keys](/fdc-cli/networking-and-scale/networks-and-join-keys/).

## fdc devices

See which devices have joined, approve waiting workers, or revoke a device's access.

```sh
fdc devices list
fdc devices inspect DEVICE_ID
fdc devices approve DEVICE_ID
fdc devices revoke DEVICE_ID
```

List shows each device's ID, roles, approval state, and whether it's connected. Approve works on a worker that is still pending. Revoke removes access for that device and leaves its join key valid, so [revoke the invite](#fdc-invite) too if the key has leaked.

## fdc host

Start a managed host, check its workers, or give a worker time to finish requests before maintenance.

```sh
fdc host preview --compare
fdc host start --config ./config/host.toml
```

Preview prints the number of available logical processors. `--compare` adds a reminder that comparing backends takes measurements from connected workers. Start reads the file you provide with `--config` and runs its roles.

From another terminal, run `fdc host status` to see workers. To drain one before stopping its service, copy its ID and give it a grace period in milliseconds.

```sh
fdc host drain WORKER_ID --deadline-millis 30000
```

To cap a running host's memory and disk use, or to drain and stop the whole host:

```sh
fdc host limits --max-memory-bytes 17179869184 --max-storage-bytes 107374182400
fdc host stop
```

Limits prints what you asked for and what now applies. Stop gives active requests up to 35 seconds to finish. Both act on the host that `fdc create --model` set up in your active context. For a host started from your own file, add `--config ./config/host.toml`.

To change which GPU support an installed host has, choose its backends, then restart it.

```sh
fdc host install-backends --backends auto
```

Your choice replaces the backends the host has now. `--backends` takes the same values as [fdc create](#fdc-create).

| Flag | When to use it |
| --- | --- |
| `--release-url <url>` | Download from a particular release directory. You can't combine it with `--bundle-dir` or `--offline`. |
| `--bundle-dir <path>` | Use a local signed bundle. |
| `--offline` | Stay with local sources. With `--backends auto`, also pass `--bundle-dir` or `--local-backend`. |
| `--local-backend <path>` | Add a backend file or folder you built yourself. FDC doesn't check its signature, so only use one you trust. Repeat it to add more. |
| `--allow-downgrade` | Allow a release older than the recorded version. |

## fdc relay

Run your own relay so devices can connect when firewalls block a direct path.

```sh
fdc relay serve --config ./relay.toml
```

`--config` points to the relay’s addresses, TLS files, and limits. The CLI looks for `fdc-relay` beside its own executable. If your relay is installed elsewhere, run the binary directly. See [self-hosted relay setup](/fdc-cli/networking-and-scale/self-hosted-relay/).

To check a running relay, set `admin_socket` in its config and run status on the same machine, as the same user:

```sh
FDC_RELAY_CONFIG=./relay.toml fdc relay status
```

A working relay prints its live counters. Otherwise you see `disabled` or `configured_unreachable`.

## fdc discover

Search local GGUF files, catalog feeds, and connected deployments for models.

```sh
fdc discover --local-only --root ./models
fdc discover --local-only --root ./models inspect model.gguf --explain
```

The first command lists files in the named root. The second narrows the results to `model.gguf`, if present. Add `--explain` to see whether the result confirms how the model can run. A local match alone can’t tell you what a worker can run.

- Repeat `--root` to search additional directories. The default is `~/.fdc/models`.
- Use `--refresh` to revalidate catalog feeds. Use `--offline` to skip network access and use available cached data. Use `--local-only` to search local files without catalog caches.
- Use `--context-length` to check a model at a specific context size. It applies to results from your connected network.

### fdc discover lan

List the FDC control services announcing themselves on your LAN. This looks for networks to join, not models.

```sh
fdc discover lan
fdc discover lan --json --interface en0 --timeout-millis 3000
```

Treat the results as unverified hints. Any machine on the LAN can announce this service, and nothing in the list is checked until you run [fdc join](#fdc-join) with a join key. You can skip this command, because `fdc join --lan` does its own lookup.

| Flag | When to use it |
| --- | --- |
| `--json` | Print the results as JSON, for scripts. |
| `--service <name>` | Look for a particular mDNS service name. `fdc create --lan` announces `_fdc-control._tcp.local`. |
| `--interface <name>` | Search on a particular network interface. |
| `--timeout-millis <ms>` | Set how long to search, in milliseconds. |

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
| Register every missing adapter in a manifest | `fdc adapter sync ./adapters.toml` |
| Also remove drained adapters the manifest leaves out | `fdc adapter sync ./adapters.toml --prune` |
| List registered adapters | `fdc adapter list` |
| Load an adapter before traffic arrives | `fdc adapter warm ADAPTER_ID` |
| Save a copy on a worker's disk without loading it | `fdc adapter warm ADAPTER_ID --to-disk` |
| Serve a set under its own model name | `fdc adapter activate --base DEPLOYMENT_ID --adapter ADAPTER_ID --as code-reviewer` |
| Deactivate a set | `fdc adapter deactivate --base DEPLOYMENT_ID --adapter ADAPTER_ID --revision ACTIVATION_REVISION` |
| Replace an adapter | `fdc adapter replace ADAPTER_ID --expected-revision RECORD_REVISION --revision adapter-r2 --digest-algorithm sha256 --digest NEW_SHA256 --byte-length NEW_BYTES --source models:adapters/adapter-r2.gguf` |
| Drain or remove an adapter | Run `fdc adapter drain ADAPTER_ID --deadline-millis 30000` to wait for workers to release it. Then use `fdc adapter remove ADAPTER_ID`. |
| Work with files offline | Use `fdc adapter convert`, `modify`, `merge`, `transfer`, or `evaluate`. The command forwards your arguments to its optional toolkit executable beside the CLI. |

When registering or replacing a file, give the file’s revision, size, and digest. `--digest-algorithm` accepts `sha256` or `blake3`. Repeat `--source ROOT:PATH` to list places workers can read the file. For replacement, `--expected-revision` checks that the record hasn’t changed since you inspected it.

When registering, repeat `--label KEY=VALUE` or `--annotation KEY=TEXT` for metadata. To identify the original base of a quantized model, supply all three of `--base-model-revision`, `--base-model-digest-algorithm`, and `--base-model-digest`. If you’re checking the vocabulary, supply `--expected-vocabulary-digest-algorithm` and `--expected-vocabulary-digest` together.

- `fdc adapter warm` returns right away and prints the adapter's state from before the request. Run it again to check progress. [Warm an adapter](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/#warm-an-adapter-before-you-need-it)
- `fdc adapter activate --as` needs a name that no deployment or other adapter set is using. Clients send it as `model`. [Name an adapter set](/fdc-cli/adapters-and-routing/mixture-of-loras/#give-the-set-a-model-name)
- `fdc adapter sync --prune` only touches base deployments that appear in the manifest, and each adapter it removes has to be drained first. [Sync a manifest](/fdc-cli/adapters-and-routing/adapter-lifecycle/#bulk-sync)

See [adapter lifecycle](/fdc-cli/adapters-and-routing/adapter-lifecycle/) and [offline toolkit commands](/fdc-cli/adapters-and-routing/adapter-toolkit/).

## fdc route

Manage rules that tell the gateway which models can handle a request.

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

`--config` points to the rules you want to add or update. Saved routes survive gateway reloads and restarts.

Preview shows which candidates a saved route picks, in order, without sending them a request. It can ask a local decision model to choose, but never a remote one or one behind an `fdc://` address. To see what a route does with the hints your app sends, add `--hint` once for each.

```sh
fdc route preview ROUTE_ID --hint task=review --hint lang=rust
```

Give explain a request ID to see why that request went where it did, or a route ID to see the route's settings. See [adapter routing](/fdc-cli/adapters-and-routing/mixture-of-loras/).

## fdc gateway

Check and run the optional HTTPS service that helps clients choose a route across FDC clusters.

```sh
fdc gateway validate --config ./gateway.toml
fdc gateway serve --config ./gateway.toml
```

Pass `--config` to select the file. Validate prints `valid` when the config and its referenced files pass. Serve prints the listen address and stays running.

From another terminal, use `fdc gateway status` to check readiness, `fdc gateway metrics` to read metrics, or `fdc gateway reload` to refresh the cluster directory from disk. Restart the gateway to apply changes to `gateway.toml` itself. These commands use `FDC_GATEWAY_CONFIG` when set, or `gateway.toml` otherwise. The wrapper looks for `fdc-gateway` beside the CLI. See [gateway setup](/fdc-cli/networking-and-scale/federation-and-gateway/).

To call a gateway from your own scripts, use `fdc gateway delegate` to get a short-lived token from your home cluster.

```sh
fdc gateway delegate --scope discovery
fdc gateway delegate --route assistant-auto
```

The first token lists the routes you can use. The second asks the gateway to choose a target for one request. FDC prints each reply as JSON, with the token in `delegation_token`.

Delegate ignores `FDC_GATEWAY_CONFIG`. It uses the API origin and credentials in your active context, and that cluster's control needs a [`[gateway]` section](/fdc-cli/reference/configuration/#enable-gateway-delegations-and-federation-on-control).

| Flag | When to use it |
| --- | --- |
| `--scope <scope>` | Choose `gateway_ingress` (the default) to ask for a route, or `discovery` to list routes. |
| `--route <name>` | Name a route the token can be used for. Repeat it to allow more. `gateway_ingress` needs at least one. |
| `--model <name>` | Limit the token to this model or specialist. Repeat it to allow more. It can't add a model you don't already have access to. |
| `--private` | Keep both the routing decision and the answer inside your clusters. |
| `--ttl <seconds>` | Ask for a shorter lifetime. The default, `0`, gives you the longest one control allows, set by `delegation_ttl_seconds`. |
| `--op-id <id>` | Set the operation ID yourself. By default, each token gets a new one. FDC runs a request once per ID, and asking again with the same ID doesn't extend the first token's lifetime. |

See [how to call the gateway over HTTPS](/fdc-cli/networking-and-scale/federation-and-gateway/#call-the-gateway-directly-over-https).

## fdc provider

Register services that choose a route or run a model request for the gateway.

```sh
fdc provider add --config ./provider.toml --purpose decision
fdc provider list
fdc provider inspect PROVIDER_ID
fdc provider test PROVIDER_ID
fdc provider remove PROVIDER_ID
```

`--config` points to the provider settings. Choose `--purpose decision` to let the provider help select a route, `--purpose execution` to let it run a request, or `--purpose both` for both jobs. `fdc provider test` can't check an `fdc://` provider. Your routing and privacy policy decides when a request leaves your cluster.

## fdc integrations

Find client integrations, inspect the way they connect, and manage the ones you install.

```sh
fdc integrations detect --category harness
fdc integrations inspect codex
```

Detect shows matching integrations with clients available on your machine. Inspect shows the named integration’s protocol and the config fields it manages.

- Use `fdc integrations list` to list known integrations. Both list and detect accept `--category` if you only want one category.
- Use `fdc integrations install ./my-plugin` or `fdc integrations update ./my-plugin/integration.toml` to install or update a plugin. Both accept a manifest or its directory. Use `fdc integrations remove my-plugin` to remove an installed plugin.
- `fdc integrations configure` accepts the same `--integration`, `--category`, `--write-config`, `--yes`, `--model`, and `--port` options as [fdc init](#fdc-init).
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

Use `--port` to pick a local port, such as one you saved with `fdc init`. If you omit it, the HTTP launcher uses an available port. See [integration setup](/fdc-cli/integrations/).

Use `fdc run mcp-stdio` to start the built-in MCP server on standard input and output. It's read-only. For cluster tools, job tools, or HTTP, use [fdc mcp](#fdc-mcp).

To let a standalone gateway pick the specialist for each request, add `--gateway` and use a route's name as the model.

```sh
fdc run --gateway ./gateway-client.toml codex -- codex --model assistant-auto
```

`--gateway` points to a [`gateway-client.toml`](/fdc-cli/reference/configuration/#gateway-client) file with the gateway's address and certificate authority. It doesn't work with `mcp-stdio`. See [how to use the gateway from fdc run](/fdc-cli/networking-and-scale/federation-and-gateway/#use-the-gateway-from-fdc-run).

## fdc mcp

Run FDC's MCP server with more control than `fdc run mcp-stdio` gives you.

```sh
fdc mcp stdio
fdc mcp serve --token-file ~/.fdc/mcp.token
```

`fdc mcp stdio` talks to one client over standard input and output, and supports MCP `2025-06-18` and `2026-07-28`. Without flags, it does the same thing as `fdc run mcp-stdio`.

`fdc mcp serve` answers `POST /mcp` over HTTP for clients that support `2026-07-28`. It runs on macOS and Linux and keeps running until you stop it.

Both commands take these flags:

| Flag | When to use it |
| --- | --- |
| `--allow-operator-tools` | Add cluster and job tools to the three read-only ones. Your cluster still checks your role on every call. |
| `--trust-elicitation` | Collect job approvals through a form in the client when there's no terminal. Needs `--allow-operator-tools`. Use it only with a client that shows you the form. |

`fdc mcp serve` also takes:

| Flag | When to use it |
| --- | --- |
| `--token-file <path>` | Required. A file with mode `0600` that holds `ROLE:tls:<certificate-sha256> <token>`. `ROLE` is `discovery`, or `operator` with `--allow-operator-tools`. |
| `--bind <address:port>` | Listen somewhere other than `127.0.0.1:8765`. Any address that isn't loopback needs TLS, and `0.0.0.0` isn't accepted. |
| `--allow-origin <origin>` | Let a browser app at this exact origin call the server. Repeat it to allow more. |
| `--tls-cert <path>`, `--tls-key <path>` | Serve HTTPS. Pass both. The key file needs mode `0600`. |

See [which tools, prompts, and resources a client gets](/fdc-cli/integrations/mcp-stdio/#what-a-client-can-do), and [how to create the token file](/fdc-cli/integrations/mcp-stdio/#serve-mcp-over-http).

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
fdc session fork SESSION_ID NEW_SESSION_ID
```

Pick the session from the list and use `--request` to point to an existing request. Use the same context and credentials when you restore.

Fork copies a saved session under a new name, so you can take a conversation in two directions. Removing one copy leaves the other intact. Run `fdc session remove SESSION_ID` when you no longer need the saved state.

## fdc token

Create, list, or revoke access tokens for your network.

```sh
fdc token create --ttl 3600
fdc token list
fdc token revoke TOKEN_ID
```

Clients send the token as a bearer credential to your network's HTTPS API. `--ttl` gives its lifetime in seconds. Create prints the token once, so save it then. See [credential storage and release trust](/fdc-cli/workloads-and-security/security-and-auth/).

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

FDC verifies the signed manifest and reports the current and available versions. Use `--dry-run` to list the files it would install. Run `fdc update` to install.

| Flag | When to use it |
| --- | --- |
| `--check` | Read and verify the manifest and check versions. This takes precedence over `--dry-run` if you pass both. |
| `--dry-run` | Verify the manifest and see the install directory and selected archives before changing files. |
| `--version <vX.Y.Z>` | Choose a release tag such as `v0.4.3`. |
| `--components <list>` | Include available components, such as `gateway,relay,host,adapter-tools`, separated by commas. |
| `--backends <list>` | Update the managed host too, and choose its GPU support. Takes the same values as [fdc create](#fdc-create). Without it, FDC keeps the backends you have. |
| `--release-url <url>` | Use a particular release download directory. The environment fallback is `FDC_RELEASE_URL`. |
| `--bundle-dir <path>` | Use a local bundle with a matching signed manifest and archives. FDC skips remote release lookup. |
| `--publisher-key <path>` | Use a trusted Ed25519 public key you supply, in 32 raw bytes or 64 hexadecimal characters. |
| `--allow-downgrade` | Allow a release older than the recorded version. |
| `--force` | Override the package-manager or same-version safeguard. |

See [downloads and verification](/fdc-cli/releases/downloads/) for package-manager updates and Windows ZIP installs.
