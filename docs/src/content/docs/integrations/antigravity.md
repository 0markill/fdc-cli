---
title: Antigravity
description: Configure and verify the Antigravity integration for FDC.
---

Use **Antigravity** to submit FDC background jobs from the IDE through the Model Context Protocol (MCP).

<a id="start-a-session"></a>

## Quick start (zero config changes)

Make sure `antigravity` is on your PATH.

```sh
fdc run antigravity
```

This opens the IDE. If you already registered the FDC MCP server, Antigravity can start it when needed. To register it for the first time, follow the next step.

<a id="opt-in-to-a-config-write"></a>

## Save it permanently (optional)

Register the FDC server in `~/.gemini/config/mcp_config.json`. Make sure the IDE can find `fdc` on its PATH. FDC's config writer asks for a model and a nonzero port even though the server speaks over standard input and output. You can use the example values here.

```sh
fdc init --integration antigravity --write-config --model my-model --port 8765
fdc run antigravity
```

FDC saves the `mcpServers.fdc` entry and prints the change. When Antigravity uses that entry, it starts the server with `fdc run mcp-stdio`.

<a id="roll-back-managed-fields"></a>

Undo the registration with this command.

```sh
fdc integrations rollback antigravity
```

Look for `Managed settings restored`. If you edited the server entry after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

<a id="verify-the-protocol"></a>

## Check that it works

Check whether FDC can load your local network settings and find the plugin.

```sh
fdc doctor --integration antigravity
```

Look for `antigravity · McpStdio` in the output. For a live check, send the server the same opening message an MCP client sends.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}' | fdc run mcp-stdio
```

Look for `"name":"fdc"` under `serverInfo` and a `tools` entry under `capabilities`.

:::note
The live doctor check is for HTTP APIs. Use the handshake above in place of `fdc doctor --integration antigravity --live --model my-model`.
:::

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration antigravity`.

Antigravity talks to the server over standard input and output. You approve each job before FDC submits it. See [MCP stdio](/fdc-cli/integrations/mcp-stdio/) for how the server works.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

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

</details>
