---
title: Claude Code
description: Configure and verify the Claude Code integration for FDC.
---

Claude Code uses the Anthropic Messages API. The executable is `claude`. The base URL is the loopback origin, without `/v1`.

| Manifest field | Value |
| --- | --- |
| ID | `claude-code` |
| Category | `harness` |
| Protocol | `anthropic_messages` |
| Detection | `binary = "claude"` |
| Live probe fixture | `claude-messages-tool-turn.json` |
| Transform | `claude_settings` |
| Config path | `~/.claude/settings.json` |

## Child process environment

| Variable | Manifest source |
| --- | --- |
| `ANTHROPIC_BASE_URL` | `loopback_origin` |
| `ANTHROPIC_API_KEY` | `session_token` |

FDC resolves these values per launch. See [integration setup](/fdc-cli/integrations/) for loopback and upstream credentials.

## Start a session

```sh
fdc init --integration claude-code
fdc run claude-code
```

## Opt in to a config write

Replace `my-model` with your deployment’s public name. Use the same port for launch when the client connects over HTTP.

```sh
fdc init --integration claude-code --write-config --model my-model --port 8765
fdc run claude-code --port 8765
```

The transform sets the model and Anthropic origin in Claude Code settings. The API key is injected in the child environment.

## Roll back managed fields

```sh
fdc integrations rollback claude-code
```

The rollback plan compares these managed fields before restoring them.

- `env.ANTHROPIC_BASE_URL`
- `model`

## Verify the protocol

After setting up the context’s API origin and credential, run a streaming tool-call probe using a model that supports tool calling.

```sh
fdc doctor --integration claude-code --live --model my-model
```

Success reports `Streaming tool call received`. This probes the upstream protocol independently of the client application.

## Shipped manifest

```toml
schema_version = 1
id = "claude-code"
display_name = "Claude Code"
category = "harness"
protocol = "anthropic_messages"
live_probe_fixture = "claude-messages-tool-turn.json"
rollback_fields = ["env.ANTHROPIC_BASE_URL", "model"]

[detection]
binary = "claude"

[env_injection]
ANTHROPIC_BASE_URL = "loopback_origin"
ANTHROPIC_API_KEY = "session_token"

[config_transform]
kind = "claude_settings"
path = "~/.claude/settings.json"
```
