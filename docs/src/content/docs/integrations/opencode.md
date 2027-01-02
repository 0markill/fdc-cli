---
title: OpenCode
description: Configure and verify the OpenCode integration for FDC.
---

Use **OpenCode** with your FDC models through an OpenAI-compatible provider.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Install `opencode` and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context). To try it without config edits, use an existing OpenCode provider that reads `FDC_BASE_URL` and `FDC_API_KEY`.

```sh
fdc run opencode
```

FDC opens OpenCode and supplies both values for this session. Select the provider and your deployed model in OpenCode.

:::tip
If you need to add an FDC provider, use the saved setup below.
:::

<a id="opt-in-to-a-config-write"></a>

## Save it permanently (optional)

Add an `fdc` provider and a model to `~/.config/opencode/opencode.json`. Replace `my-model` with your model's public name. Use the same local port when you save the provider and when you launch OpenCode.

```sh
fdc init --integration opencode --write-config --model my-model --port 8765
fdc run opencode --port 8765
```

The first command prints the settings FDC wrote. The second opens OpenCode with a temporary key. Select the `fdc` provider and the model you added.

<a id="roll-back-managed-fields"></a>

Undo the provider edit with this command.

```sh
fdc integrations rollback opencode
```

Look for `Managed settings restored`. If a setting changed after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

## Keep the model list current

FDC's native bundle for OpenCode is a local plugin in `integrations/opencode`. When OpenCode starts through `fdc run opencode`, the plugin asks FDC which models are available and hides any saved `fdc` models that aren't. It doesn't add new ones, so save each model with the command above first. Restart OpenCode to refresh the list.

The bundle isn't in the release archives, so you need a [checkout of the engine source](/fdc-cli/integrations/#build-a-local-marketplace). It targets `@opencode/plugin` `2.7.0`. It passes FDC's offline checks but hasn't been confirmed inside OpenCode yet.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a Chat Completions request directly to your model API.

```sh
fdc doctor --integration opencode --live --model my-model
```

Look for `Streaming tool call received`. To check your OpenCode provider settings, select the model in OpenCode and send a prompt.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration opencode`.

FDC sets `FDC_BASE_URL` to a local URL ending in `/v1` and puts a temporary key in `FDC_API_KEY`. The manifest includes `model_sync = "client_catalog"`. The saved provider contains the single model you pass with `--model`.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "opencode"
display_name = "OpenCode"
category = "harness"
protocol = "openai_chat"
live_probe_fixture = "opencode-provider-turn.json"
rollback_fields = [
  "providers.fdc.package",
  "providers.fdc.settings.baseURL",
  "providers.fdc.settings.apiKey",
  "providers.fdc.models",
]

[detection]
config_path = "~/.config/opencode"
binary = "opencode"

[env_injection]
FDC_BASE_URL = "loopback_v1"
FDC_API_KEY = "session_token"

[config_transform]
kind = "opencode_provider"
path = "~/.config/opencode/opencode.json"
provider = "fdc"
package = "@opencode/ai/providers/openai-compatible"
model_sync = "client_catalog"
```

</details>
