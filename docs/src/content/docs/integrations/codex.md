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

Save a named profile called `fdc` in `~/.codex/config.toml` so you can reuse your model and connection settings. Replace `my-model` with the model's public name. Use the same local port when you save the profile and when you launch Codex.

```sh
fdc init --integration codex --write-config --model my-model --port 8765
fdc run codex --port 8765 -- codex --profile fdc
```

The first command prints the settings FDC wrote. The second opens Codex with the saved profile and supplies its temporary key.

<a id="roll-back-managed-fields"></a>

Undo the edit with this command.

```sh
fdc integrations rollback codex
```

Look for `Managed settings restored`. If a setting changed after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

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
  "profiles.fdc.model_provider",
  "profiles.fdc.model",
  "model_providers.fdc.name",
  "model_providers.fdc.base_url",
  "model_providers.fdc.env_key",
  "model_providers.fdc.wire_api",
]

[detection]
binary = "codex"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "codex_profile"
path = "~/.codex/config.toml"
provider = "fdc"
wire_api = "responses"
```

</details>
