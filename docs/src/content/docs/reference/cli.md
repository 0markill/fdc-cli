---
title: CLI reference
description: Syntax and behavior for all 27 top-level FDC commands.
---

Run `fdc <command> --help` or `fdc <group> <command> --help` for the installed binary’s parser help. The CLI exposes 27 top-level commands. Angle brackets indicate required values and square brackets indicate optional arguments. Repeat arguments marked repeatable. The examples use placeholders such as `<id>` to describe syntax.

| Global option | Behavior |
| --- | --- |
| `--context <name>` | Override the active network context for this invocation. |
| `--plugin-dir <path>` | Override normal plugin discovery with one or more explicit directories. Repeat to add search directories. |
| `-h`, `--help` | Show usage for the selected command. |
| `-V`, `--version` | Show the top-level CLI version. |

## fdc create

```text
fdc create --config <path> [--relay off] [--bundle-dir <path>] [--release-url <url>] [--offline]
```

Starts a managed host with the supplied host configuration. Relay defaults to `off`. Configure other relay behavior in the role files. The parser also accepts the deployment source flags from [fdc deploy](#fdc-deploy), but the handler directs model deployment to `deploy` after startup. Signed component resolution uses an installed bundle, a local bundle directory, or an explicit release URL. `--offline` restricts resolution to local sources. The create path reads the trusted publisher key at `~/.fdc/publisher.ed25519`.

## fdc join

```text
fdc join [--key-file <path> | --stdin] [--role client|worker|client+worker]
```

Default role is `client`. The fallback ticket source is `FDC_JOIN_KEY`. The current command validates the ticket and then requires a pinned client redemption binding.

## fdc apply

```text
fdc apply <config> [--dry-run]
```

Validates a managed host TOML and runs its configured roles. Dry-run reports the roles it would start.

## fdc init

```text
fdc init [--integration <id>] [--category <category>] [--write-config] [--model <name>] [--port <port>]
```

Interactively selects an integration when needed, or lists matches on noninteractive stdin. `--write-config` requires a selected integration, model name and nonzero port for a supported persistent transform.

## fdc status

```text
fdc status
```

Reports active context, connected workers and deployment readiness.

## fdc doctor

```text
fdc doctor [--integration <id>] [--live] [--model <name>]
```

Checks local client configuration. The HTTP live probe needs `--integration`, `--model`, and configured API origin and credentials. See [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/).

## fdc context

```text
fdc context list
fdc context use <name>
fdc context show
fdc context remove <name>
```

Selects and manages stored operator connections. Remove refuses the active context.

## fdc invite

```text
fdc invite create --ttl <seconds> [--max-uses <count>] [--approve-nodes] [--pool <name>] [--library <name>]
fdc invite list
fdc invite inspect <id>
fdc invite revoke <id> [--revoke-devices]
```

Repeat `--pool` and `--library` to name additional scopes. These forms currently require an identity-management RPC binding.

## fdc devices

```text
fdc devices list
fdc devices inspect <id>
fdc devices approve <id>
fdc devices revoke <id>
```

List and inspect delegate to worker inventory. Approve and revoke currently require an identity-management RPC binding.

## fdc host

```text
fdc host preview [--compare]
fdc host start --config <path>
fdc host status
fdc host limits [--max-memory-bytes <bytes>] [--max-storage-bytes <bytes>]
fdc host drain <id> --deadline-millis <ms>
fdc host stop
```

Preview reports logical processors. A comparison requires measured reports. Start runs the managed host, status queries workers, and drain requests a worker grace period. Limits and stop currently require a host management endpoint.

## fdc relay

```text
fdc relay serve --config <path>
fdc relay status
```

Invokes the executable-adjacent relay component. The standalone relay currently accepts serve, so use a supervisor and listener checks for service status.

## fdc discover

```text
fdc discover [--for <purpose>] [--context-length <tokens>] [--refresh] [--offline] [--local-only] [--root <path>]
fdc discover [discovery options] inspect <id> [--explain]
```

Repeat `--root` for local search roots. `--offline` skips network retrieval and `--local-only` skips remote sources and their caches. The current handler parses the purpose and context-length selectors but leaves ranking to later inspection.

## fdc catalog

```text
fdc catalog list
fdc catalog add <name> <url>
fdc catalog remove <name>
fdc catalog refresh
```

Manage named HTTPS catalog feeds and refresh the local cache.

## fdc models

```text
fdc models
```

List deployments visible to the active operator connection.

## fdc deploy

```text
fdc deploy --manifest <path> [--model <source>] [--mirror <source>] [--context-length <tokens>]
```

The manifest is a flat TOML deployment document. Repeat `--mirror` with `--model` for extra locators of the same artifact. Explicit context length overrides the manifest value. See [manifest fields and sources](/fdc-cli/models/deploying-models/).

## fdc undeploy

```text
fdc undeploy <id> --deadline-millis <ms>
```

Drain with `finish-admitted` and delete the deployment record after drain succeeds.

## fdc adapter

```text
fdc adapter register <adapter-id> --base <deployment-id> --revision <revision>
    --digest-algorithm <algorithm> --digest <hex> --byte-length <bytes>
    [--source <ROOT:PATH>] [--label <KEY=VALUE>] [--annotation <KEY=TEXT>]
    [--base-model-revision <revision> --base-model-digest-algorithm <algorithm> --base-model-digest <hex>]
    [--expected-vocabulary-digest-algorithm <algorithm> --expected-vocabulary-digest <hex>]
fdc adapter sync <path> [--prune]
fdc adapter list
fdc adapter inspect <id>
fdc adapter activate --base <deployment-id> --adapter <id> [--adapter <id>] [--as <alias>]
fdc adapter deactivate --base <deployment-id> --adapter <id> [--adapter <id>] --revision <revision>
fdc adapter warm <id> [--to-disk]
fdc adapter replace <adapter-id> --expected-revision <revision> --revision <revision>
    --digest-algorithm <algorithm> --digest <hex> --byte-length <bytes> [--source <ROOT:PATH>]
fdc adapter drain <id> --deadline-millis <ms>
fdc adapter remove <id>
fdc adapter convert [tool arguments...]
fdc adapter modify [tool arguments...]
fdc adapter merge [tool arguments...]
fdc adapter transfer [tool arguments...]
fdc adapter evaluate [tool arguments...]
```

Sources, labels and annotations are repeatable. Artifact digest algorithms are `sha256` and `blake3`. Use the indicated base-model identity flags together and the two vocabulary digest flags together. Activation requires at least one adapter in the handler. Sync, warm and alias activation currently need a compatible control client. Tool arguments are forwarded to the matching optional executable. See [adapter lifecycle](/fdc-cli/adapters-and-routing/adapter-lifecycle/) and [Adapter Toolkit](/fdc-cli/adapters-and-routing/adapter-toolkit/).

## fdc route

```text
fdc route create --config <path>
fdc route list
fdc route inspect <id>
fdc route update --config <path>
fdc route preview <id>
fdc route explain <id>
fdc route disable <id>
fdc route remove <id>
```

The wrapper parses and forwards these forms. The current standalone gateway parser does not implement them. See [route configuration](/fdc-cli/adapters-and-routing/mixture-of-loras/).

## fdc gateway

```text
fdc gateway serve --config <path>
fdc gateway status
fdc gateway validate --config <path>
fdc gateway reload
fdc gateway metrics
```

Status, reload and metrics use `FDC_GATEWAY_CONFIG` or `gateway.toml` in the standalone component.

## fdc provider

```text
fdc provider add --config <path> --purpose <decision|execution|both>
fdc provider list
fdc provider inspect <id>
fdc provider test <id>
fdc provider remove <id>
```

The wrapper parses and forwards these forms. The current standalone gateway parser does not implement them.

## fdc integrations

```text
fdc integrations list [--category <category>]
fdc integrations inspect <id>
fdc integrations detect [--category <category>]
fdc integrations install <path>
fdc integrations configure [--integration <id>] [--category <category>] [--write-config] [--model <name>] [--port <port>]
fdc integrations update <path>
fdc integrations remove <id>
fdc integrations rollback <id>
```

Install and update accept a manifest file or its directory. Configure shares the [init](#fdc-init) arguments. Rollback applies recorded settings when the managed fields still match the write.

## fdc run

```text
fdc run <name> [--port <port>] [-- <program> [args...]]
fdc run --integration <id> [--port <port>] -- <program> [args...]
```

Named CLI integrations can derive the detected binary. SDKs need an explicit child command. For the built-in stdio server use `fdc run mcp-stdio`. Omit `--port` to let the HTTP session bind an available ephemeral port.

## fdc job

```text
fdc job submit --operation-id <id> --deployment <id> --created-revision <revision>
    --deadline <unix-ms> --retain <unix-ms> --input-file <path> [--private | --allow-external-fallback]
fdc job list
fdc job watch <id>
fdc job result <id> --output-file <path>
fdc job cancel <id>
```

Privacy is the default. See [deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/) for operation identity and retention.

## fdc session

```text
fdc session list
fdc session inspect <id>
fdc session save <id> --request <request-id>
fdc session restore <id>
fdc session fork <id> <name>
fdc session remove <id>
```

Fork currently requires an unavailable session RPC. The other commands delegate to session operations.

## fdc token

```text
fdc token create --ttl <seconds>
fdc token list
fdc token revoke <id>
```

These forms currently require an identity-management RPC binding.

## fdc profile

```text
fdc profile export [--base64]
fdc profile import [--file <path>]
```

Import reads `FDC_CONFIG_B64` without `--file`. Import refuses an existing client config.

## fdc update

```text
fdc update [--check] [--dry-run] [--version <vX.Y.Z>] [--components <list>]
    [--release-url <url>] [--bundle-dir <path>] [--publisher-key <path>]
    [--allow-downgrade] [--force]
```

| Flag | Purpose |
| --- | --- |
| `--check` | Verify the signed manifest and report current and available versions. |
| `--dry-run` | Verify the signed manifest and report the install directory and selected archives. If both are supplied, `--check` takes precedence. |
| `--version <vX.Y.Z>` | Resolve a specific release tag. |
| `--components <list>` | Add a comma-separated set such as `gateway,relay,host,adapter-tools`, subject to the manifest’s available assets. |
| `--release-url <url>` | Set the release download directory. `FDC_RELEASE_URL` is the environment fallback. |
| `--bundle-dir <path>` | Prefer a local bundle with a matching release manifest. |
| `--publisher-key <path>` | Use an explicitly trusted Ed25519 public key in raw or hexadecimal format. |
| `--allow-downgrade` | Allow a release older than the recorded version. |
| `--force` | Override the package-manager or same-version safeguard. |

See [downloads and verification](/fdc-cli/releases/downloads/) for package-manager and Windows behavior.
