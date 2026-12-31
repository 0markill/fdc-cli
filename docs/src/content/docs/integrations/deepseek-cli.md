---
title: DeepSeek TUI
description: Configure and verify the DeepSeek TUI integration for FDC.
---

DeepSeek TUI uses OpenAI Chat Completions. The manifest pins client version `0.8.35` and names the `openai` provider. Discovery checks for the `deepseek` executable. Confirm the version separately.

| Manifest field | Value |
| --- | --- |
| ID | `deepseek-cli` |
| Category | `harness` |
| Protocol | `openai_chat` |
| Detection | `binary = "deepseek"` |
| Live probe fixture | `deepseek-chat-tool-turn.json` |
| Transform | `session_only` |
| Config path | Session only |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `OPENAI_BASE_URL` | `loopback_v1` |
| `OPENAI_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

```sh
fdc init --integration deepseek-cli
fdc run deepseek-cli
```

## Config and rollback

The transform is `session_only` and `rollback_fields = []`. End the child process to end the session. `fdc init --integration deepseek-cli --write-config` and `fdc integrations rollback deepseek-cli` return the session-only setup error.

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration deepseek-cli --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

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
