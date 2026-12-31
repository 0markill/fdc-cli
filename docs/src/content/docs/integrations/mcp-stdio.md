---
title: MCP stdio
description: Configure and verify the MCP stdio integration for FDC.
---

Explicitly select this plugin from the client’s MCP configuration. The server speaks newline-delimited JSON-RPC over stdio and exposes `submit_job`. Job submission requires interactive operator consent bound to the exact job.

| Manifest field | Value |
| --- | --- |
| ID | `mcp-stdio` |
| Category | `mcp` |
| Protocol | `mcp_stdio` |
| Detection | `mode = "explicit"` |
| Live probe fixture | `mcp-initialize` |
| Transform | `session_only` |
| Config path | Session only |

The manifest declares an empty `env_injection` table.

## Start a session

```sh
fdc init --integration mcp-stdio
fdc run mcp-stdio
```

## Config and rollback

The transform is `session_only` and `rollback_fields = []`. End the child process to end the session. `fdc init --integration mcp-stdio --write-config` and `fdc integrations rollback mcp-stdio` return the session-only setup error.

## Verify the protocol

`fdc doctor --integration mcp-stdio` checks local configuration. The current `fdc doctor --integration mcp-stdio --live --model my-model` path is HTTP-only and does not run the `mcp-initialize` fixture. Use the stdio handshake directly.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}' | fdc run mcp-stdio
```

Expect a JSON-RPC result with `serverInfo.name` set to `fdc` and a `tools` capability.

## Shipped manifest

```toml
schema_version = 1
id = "mcp-stdio"
display_name = "MCP stdio"
category = "mcp"
protocol = "mcp_stdio"
live_probe_fixture = "mcp-initialize"
rollback_fields = []

[detection]
mode = "explicit"

[env_injection]

[config_transform]
kind = "session_only"
```
