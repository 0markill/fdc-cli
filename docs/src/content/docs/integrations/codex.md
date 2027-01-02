---
title: Codex CLI
description: Configure and verify the Codex CLI integration for FDC.
---

Use **Codex CLI** with your local or shared FDC models while keeping your usual OpenAI setup.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Install the `codex` executable and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context).

```sh
fdc run codex
```

FDC opens Codex with a local API URL and a temporary key for this session. Choose your deployed model by its public name in Codex.

<a id="opt-in-to-a-config-write"></a>

## Save it permanently (optional)

Save a named profile called `fdc` so you can reuse your model and connection settings. Replace `my-model` with the model's public name. Use the same local port when you save the profile and when you launch Codex.

```sh
fdc init --integration codex --write-config --model my-model --port 8765
fdc run codex --port 8765 -- codex --profile fdc
```

The first command prints the settings FDC wrote. The second opens Codex with the saved profile and supplies its temporary key.

Where the profile goes depends on your version of FDC:

| FDC version | File | Settings |
| --- | --- | --- |
| v0.4.2 | `~/.codex/config.toml` | Under `[profiles.fdc]` |
| Newer than v0.4.2 | `$CODEX_HOME/fdc.config.toml`, or `~/.codex/fdc.config.toml` by default | `model` and `model_provider` at the top level |

Newer builds leave your `config.toml` alone.

:::caution[Updating from v0.4.2 or earlier]
If you saved a profile with an older version, run `fdc integrations rollback codex` once after you update. Then save it again with the command above. FDC won't write the new profile until the old one is rolled back.
:::

<a id="roll-back-managed-fields"></a>

Undo the edit with this command.

```sh
fdc integrations rollback codex
```

Look for `Managed settings restored`. If a setting changed after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

## Add the FDC plugin

The native plugin gives Codex FDC's [MCP server](/fdc-cli/integrations/mcp-stdio/) and a skill for looking up models and checking fit. It's newer than v0.4.2, so you need an `fdc` build from `main`.

First, [build a local marketplace folder](/fdc-cli/integrations/#build-a-local-marketplace). Then add it and install the plugin:

```sh
codex plugin marketplace add "$HOME/fdc-marketplace"
codex plugin add fdc@fdc-official-marketplace
codex mcp list
```

Look for `fdc` with the arguments `run mcp-stdio` and the status `enabled`.

The plugin's server is read-only. To let Codex read tuning advice and manage background jobs, add a second server. You still [approve each job](/fdc-cli/integrations/mcp-stdio/#approve-each-job).

```sh
codex mcp add fdc-operator -- fdc mcp stdio --allow-operator-tools
```

To remove the plugin, run `codex plugin remove fdc@fdc-official-marketplace`.

The plugin installs and registers its tools in Codex `0.180.0`.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a request to your model API using the same format as Codex.

```sh
fdc doctor --integration codex --live --model my-model
```

Look for `Streaming tool call received`. To check Codex itself, send a prompt from the session you opened above.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration codex`.

Codex uses the OpenAI Responses API. FDC gives Codex a local URL ending in `/v1` through `OPENAI_BASE_URL` and a temporary key through `OPENAI_API_KEY`. The saved profile reads its key from that same variable.

This is the manifest on `main`. In v0.4.2, `path` is `~/.codex/config.toml`, and the first two rollback fields start with `profiles.fdc.`.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "codex"
display_name = "Codex CLI"
category = "harness"
protocol = "openai_responses"
live_probe_fixture = "codex-responses-turn.json"
rollback_fields = [
  "model_provider",
  "model",
  "model_providers.fdc.name",
  "model_providers.fdc.base_url",
  "model_providers.fdc.env_key",
  "model_providers.fdc.wire_api",
]

[detection]
config_path = "~/.codex"
binary = "codex"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "codex_profile"
path = "~/.codex/fdc.config.toml"
provider = "fdc"
wire_api = "responses"
```

</details>
