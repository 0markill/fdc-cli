---
title: OpenCode
description: Configure and verify the OpenCode integration for FDC.
---

OpenCode uses OpenAI Chat Completions. FDC injects `FDC_BASE_URL` and `FDC_API_KEY`; the client needs an OpenAI-compatible provider that reads those values.

| Manifest field | Value |
| --- | --- |
| ID | `opencode` |
| Category | `harness` |
| Protocol | `openai_chat` |
| Detection | `binary = "opencode"` |
| Live probe fixture | `opencode-provider-turn.json` |
| Transform | `opencode_provider` |
| Config path | `~/.config/opencode/opencode.json` |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `FDC_BASE_URL` | `loopback_v1` |
| `FDC_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

```sh
fdc init --integration opencode
fdc run opencode
```

## Opt in to a config write

Replace `my-model` with your deployment’s public name. Use the same port for launch when the client connects over HTTP.

```sh
fdc init --integration opencode --write-config --model my-model --port 8765
fdc run opencode --port 8765
```

The opt-in configuration writes the `fdc` provider and the supplied model entry. Select that provider and model in OpenCode. The manifest declares `model_sync = "client_catalog"`; the current transform writes the model passed to `--model`.

## Roll back managed fields

```sh
fdc integrations rollback opencode
```

The rollback plan compares these managed fields before restoring them.

- `providers.fdc.package`
- `providers.fdc.settings.baseURL`
- `providers.fdc.settings.apiKey`
- `providers.fdc.models`

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration opencode --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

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
