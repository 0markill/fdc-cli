---
title: Anthropic SDK
description: Configure and verify the Anthropic SDK integration for FDC.
---

Use the **Anthropic SDK** for Python or TypeScript to send Messages API requests to your local or shared FDC models.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Install `anthropic` for Python or `@anthropic-ai/sdk` for TypeScript, and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context). In your app, use the SDK's Messages API methods and set the model to its public name in FDC. Let the SDK read the URL and key from the environment.

```sh
fdc run --integration anthropic-sdk -- python3 app.py
```

Replace `app.py` with your Python entry point. FDC starts the command after `--` and passes it a local API URL and a temporary key.

## Example app

Save this as `app.py`, and replace `my-model` with your model's public name.

```python
from anthropic import Anthropic

client = Anthropic()  # Reads the URL and key that FDC sets.
message = client.messages.create(
    model="my-model", max_tokens=64, messages=[{"role": "user", "content": "Say hello."}]
)
for block in message.content:
    if block.type == "text":
        print(block.text)
```

Or save the TypeScript version as `app.ts` in a project with `"type": "module"` in its `package.json`:

```ts
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic(); // Reads the URL and key that FDC sets.
const message = await client.messages.create({
  model: "my-model",
  max_tokens: 64,
  messages: [{ role: "user", content: "Say hello." }],
});
for (const block of message.content) {
  if (block.type === "text") console.log(block.text);
}
```

Run it with a Node.js version that can run TypeScript files directly:

```sh
fdc run --integration anthropic-sdk -- node app.ts
```

Your model's greeting prints in the terminal. The engine source has fuller versions of both in `integrations/sdks`. They pass FDC's offline checks and haven't been run against a live cluster yet.

<a id="config-and-rollback"></a>

## Save it permanently (optional)

Your connection lasts until your app exits. Config writes (`fdc init --integration anthropic-sdk --write-config`) and rollback (`fdc integrations rollback anthropic-sdk`) are unavailable for this plugin.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a Messages API request directly to your model API.

```sh
fdc doctor --integration anthropic-sdk --live --model my-model
```

Look for `Streaming tool call received`. Run your app through FDC to check that the app picks up its session settings.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration anthropic-sdk`.

Choose the plugin by ID when you launch your app. `fdc integrations detect` looks for installed programs, so it doesn't list SDKs. FDC gives the SDK a local URL through `ANTHROPIC_BASE_URL` and a temporary key through `ANTHROPIC_API_KEY`. The SDK adds its API path.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "anthropic-sdk"
display_name = "Anthropic SDK"
category = "sdk"
protocol = "anthropic_messages"
live_probe_fixture = "claude-messages-tool-turn.json"
rollback_fields = []

[detection]
mode = "explicit"

[env_injection]
ANTHROPIC_BASE_URL = "loopback_origin"
ANTHROPIC_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```

</details>
