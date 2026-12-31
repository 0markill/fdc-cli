---
title: OpenAI SDK
description: Configure and verify the OpenAI SDK integration for FDC.
---

Install the `openai` module in your Python environment. Launch your existing application through FDC and select its Responses API methods. The injected base URL already ends in `/v1`.

| Manifest field | Value |
| --- | --- |
| ID | `openai-sdk` |
| Category | `sdk` |
| Protocol | `openai_responses` |
| Detection | `module = "openai"` |
| Live probe fixture | `codex-responses-turn.json` |
| Transform | `session_only` |
| Config path | Session only |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `OPENAI_BASE_URL` | `loopback_v1` |
| `OPENAI_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

Select this SDK explicitly. Passive detection currently checks binaries on PATH; it does not test Python imports.

```sh
fdc init --integration openai-sdk
fdc run --integration openai-sdk -- python3 app.py
```

## Config and rollback

The transform is `session_only` and `rollback_fields = []`. End the child process to end the session. `fdc init --integration openai-sdk --write-config` and `fdc integrations rollback openai-sdk` return the session-only setup error.

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration openai-sdk --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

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
