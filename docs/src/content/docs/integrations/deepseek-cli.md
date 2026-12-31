---
title: DeepSeek TUI
description: Configure and verify the DeepSeek TUI integration for FDC.
---

Use **DeepSeek TUI** with your FDC models for a single terminal session.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Use DeepSeek TUI version `0.8.35` with its `openai` provider. Make sure `deepseek` is on your PATH and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context).

```sh
fdc run deepseek-cli
```

FDC opens DeepSeek TUI with a local API URL and a temporary key. Use the `openai` provider and select your model by its public name.

<a id="config-and-rollback"></a>

## Save it permanently (optional)

Close DeepSeek TUI to end the session. Config writes (`fdc init --integration deepseek-cli --write-config`) and rollback (`fdc integrations rollback deepseek-cli`) are unavailable for this plugin.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a Chat Completions request directly to your model API.

```sh
fdc doctor --integration deepseek-cli --live --model my-model
```

Look for `Streaming tool call received`. To check DeepSeek TUI itself, send a prompt from the session you opened above.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration deepseek-cli`.

Discovery looks for the `deepseek` executable on PATH. Check the installed version separately. FDC sets `OPENAI_BASE_URL` to a local URL ending in `/v1` and puts a temporary key in `OPENAI_API_KEY`.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "deepseek-cli"
display_name = "DeepSeek TUI"
category = "harness"
protocol = "openai_chat"
pinned_cli_version = "0.8.35"
live_probe_fixture = "deepseek-chat-tool-turn.json"
rollback_fields = []

[detection]
binary = "deepseek"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "session_only"
provider = "openai"
```

</details>
