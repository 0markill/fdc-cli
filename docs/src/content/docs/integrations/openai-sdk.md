---
title: OpenAI SDK
description: Configure and verify the OpenAI SDK integration for FDC.
---

Use the **OpenAI Python SDK** to send Responses API requests to your local or shared FDC models.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Install the `openai` module in your Python environment and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context). In your app, use the SDK's Responses API methods and set the model to its public name in FDC. Let the SDK read the URL and key from the environment.

```sh
fdc run --integration openai-sdk -- python3 app.py
```

Replace `app.py` with your Python entry point. FDC starts the command after `--` and passes it a local API URL and a temporary key.

<a id="config-and-rollback"></a>

## Save it permanently (optional)

Your connection lasts until your app exits. Config writes (`fdc init --integration openai-sdk --write-config`) and rollback (`fdc integrations rollback openai-sdk`) are unavailable for this plugin.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a Responses API request directly to your model API.

```sh
fdc doctor --integration openai-sdk --live --model my-model
```

Look for `Streaming tool call received`. Run your app through FDC to check that the app picks up its session settings.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration openai-sdk`.

Choose the plugin by ID when you launch your app. Integration detection looks for executables on PATH and skips Python imports. FDC sets `OPENAI_BASE_URL` to a local URL ending in `/v1` and puts a temporary key in `OPENAI_API_KEY`.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "openai-sdk"
display_name = "OpenAI SDK"
category = "sdk"
protocol = "openai_responses"
live_probe_fixture = "codex-responses-turn.json"
rollback_fields = []

[detection]
module = "openai"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```

</details>
