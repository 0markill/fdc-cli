---
title: Antigravity
description: Configure and verify the Antigravity integration for FDC.
---

Antigravity connects as an MCP client. For automatic server registration, use the opt-in config below. The IDE starts `fdc run mcp-stdio` for the server, so make `fdc` available on the IDE’s PATH.

| Manifest field | Value |
| --- | --- |
| ID | `antigravity` |
| Category | `ide` |
| Protocol | `mcp_stdio` |
| Detection | `binary = "antigravity"` |
| Live probe fixture | `mcp-initialize` |
| Transform | `mcp_server` |
| Config path | `~/.gemini/config/mcp_config.json` |

The manifest declares an empty `env_injection` table.

## Start a session

```sh
fdc init --integration antigravity
fdc run antigravity
```

## Opt in to a config write

Replace `my-model` with your deployment’s public name. Use the same port for launch when the client connects over HTTP.

```sh
fdc init --integration antigravity --write-config --model my-model --port 8765
fdc run antigravity
```

The transform adds `mcpServers.fdc` and launches the stdio server with `fdc run mcp-stdio`. The init parser still requires a model and port for the config write. The MCP process uses stdio.

## Roll back managed fields

```sh
fdc integrations rollback antigravity
```

The rollback plan compares these managed fields before restoring them.

- `mcpServers.fdc`

## Verify the protocol

`fdc doctor --integration antigravity` checks local configuration. The current `fdc doctor --integration antigravity --live --model my-model` path is HTTP-only and does not run the `mcp-initialize` fixture. Use the stdio handshake directly.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}' | fdc run mcp-stdio
```

Expect a JSON-RPC result with `serverInfo.name` set to `fdc` and a `tools` capability.

## Shipped manifest

```toml
schema_version = 1
id = "antigravity"
display_name = "Antigravity"
category = "ide"
protocol = "mcp_stdio"
live_probe_fixture = "mcp-initialize"
rollback_fields = ["mcpServers.fdc"]

[detection]
binary = "antigravity"

[env_injection]

[config_transform]
kind = "mcp_server"
path = "~/.gemini/config/mcp_config.json"
```
