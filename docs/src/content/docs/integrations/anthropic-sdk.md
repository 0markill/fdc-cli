---
title: Anthropic SDK
description: Configure and verify the Anthropic SDK integration for FDC.
---

Install the `anthropic` module in your Python environment. Launch your existing application through FDC and select the Messages API. The injected base URL is the origin; the SDK adds its API path.

| Manifest field | Value |
| --- | --- |
| ID | `anthropic-sdk` |
| Category | `sdk` |
| Protocol | `anthropic_messages` |
| Detection | `module = "anthropic"` |
| Live probe fixture | `claude-messages-tool-turn.json` |
| Transform | `session_only` |
| Config path | Session only |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `ANTHROPIC_BASE_URL` | `loopback_origin` |
| `ANTHROPIC_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

Select this SDK explicitly. Passive detection currently checks binaries on PATH; it does not test Python imports.

```sh
fdc init --integration anthropic-sdk
fdc run --integration anthropic-sdk -- python3 app.py
```

## Config and rollback

The transform is `session_only` and `rollback_fields = []`. End the child process to end the session. `fdc init --integration anthropic-sdk --write-config` and `fdc integrations rollback anthropic-sdk` return the session-only setup error.

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration anthropic-sdk --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

```toml
schema_version = 1
id = "anthropic-sdk"
display_name = "Anthropic SDK"
category = "sdk"
protocol = "anthropic_messages"
live_probe_fixture = "claude-messages-tool-turn.json"
rollback_fields = []

[detection]
module = "anthropic"

[env_injection]
ANTHROPIC_BASE_URL = "loopback_origin"
ANTHROPIC_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```
