---
title: MCP stdio
description: Configure and verify the MCP stdio integration for FDC.
---

Connect an **MCP client** to FDC so it can ask you to approve and submit background jobs with a deadline.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Run the FDC server directly to try it from your terminal.

```sh
fdc run mcp-stdio
```

The server waits quietly for input. It reads one JSON-RPC message per line from standard input and writes replies to standard output. Press Ctrl+C to stop it, or try the handshake below to see a reply.

<a id="config-and-rollback"></a>

## Save it permanently (optional)

To connect your client, add a server in its MCP settings with command `fdc` and arguments `["run", "mcp-stdio"]`. Make sure your client can find `fdc` on its PATH. The client starts the server when it needs it.

To undo a manual setup, remove the entry from your MCP client. Config writes (`fdc init --integration mcp-stdio --write-config`) and rollback (`fdc integrations rollback mcp-stdio`) are unavailable for this plugin. For automatic registration and rollback in Antigravity, use the [Antigravity plugin](/fdc-cli/integrations/antigravity/).

<a id="verify-the-protocol"></a>

## Check that it works

Check whether FDC can load your local network settings and find the plugin.

```sh
fdc doctor --integration mcp-stdio
```

Look for `mcp-stdio · McpStdio` in the output. For a live check, send the server the same opening message an MCP client sends.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}' | fdc run mcp-stdio
```

Look for `"name":"fdc"` under `serverInfo` and a `tools` entry under `capabilities`.

:::note
The live doctor check is for HTTP APIs. Use the handshake above in place of `fdc doctor --integration mcp-stdio --live --model my-model`.
:::

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration mcp-stdio`.

The server exposes the `submit_job` tool. You must approve each submission interactively. Your approval applies only to the exact job you reviewed.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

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

</details>
