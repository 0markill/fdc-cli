---
title: Codex CLI
description: Configure and verify the Codex CLI integration for FDC.
---

Codex uses the OpenAI Responses API. Install the `codex` executable and choose the public model name from your FDC deployment.

| Manifest field | Value |
| --- | --- |
| ID | `codex` |
| Category | `harness` |
| Protocol | `openai_responses` |
| Detection | `binary = "codex"` |
| Live probe fixture | `codex-responses-turn.json` |
| Transform | `codex_profile` |
| Config path | `~/.codex/config.toml` |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `OPENAI_BASE_URL` | `loopback_v1` |
| `OPENAI_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

```sh
fdc init --integration codex
fdc run codex
```

## Opt in to a config write

Replace `my-model` with your deployment’s public name. Use the same port for launch when the client connects over HTTP.

```sh
fdc init --integration codex --write-config --model my-model --port 8765
fdc run codex --port 8765 -- codex --profile fdc
```

The opt-in transform creates the named profile `fdc`. Select it with `--profile fdc`. The profile reads the child session credential through `OPENAI_API_KEY`.

## Roll back managed fields

```sh
fdc integrations rollback codex
```

The rollback plan compares these managed fields before restoring them.

- `profiles.fdc.model_provider`
- `profiles.fdc.model`
- `model_providers.fdc.name`
- `model_providers.fdc.base_url`
- `model_providers.fdc.env_key`
- `model_providers.fdc.wire_api`

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration codex --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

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
