---
title: Antigravity
description: Configure and verify the Antigravity integration for FDC.
---

Connect **Antigravity** to FDC through the Model Context Protocol (MCP), so its agent can work with your models from the IDE.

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

What the agent can do depends on your version of FDC. In v0.4.2, it can submit background jobs. In newer builds, this entry is read-only, and the agent can look up models and routes and check whether a model fits.

To use [cluster and job tools](/fdc-cli/integrations/mcp-stdio/#allow-cluster-and-job-tools) on a newer build, add a second entry next to `fdc`. If you leave the `fdc` entry as it is, rollback keeps working.

```json
"fdc-operator": { "command": "fdc", "args": ["mcp", "stdio", "--allow-operator-tools"] }
```

Submitting or cancelling a job also needs a way to [approve it](/fdc-cli/integrations/mcp-stdio/#approve-each-job). That hasn't been confirmed inside Antigravity yet.

<a id="roll-back-managed-fields"></a>

Undo the registration with this command.

```sh
fdc integrations rollback antigravity
```

Look for `Managed settings restored`. If you edited the server entry after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

<a id="verify-the-protocol"></a>

## Check that it works

Check that FDC can load your network settings and that its MCP server answers.

```sh
fdc doctor --integration antigravity --live
```

Look for `MCP initialize succeeded (local handler)`. This check runs on your machine and doesn't open Antigravity. To check the IDE itself, ask its agent to list your FDC models.

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration antigravity`.

Antigravity talks to the server over standard input and output. See [MCP server](/fdc-cli/integrations/mcp-stdio/) for how it works.

Newer builds also have a native bundle in `integrations/antigravity`. It has the same server entry, a skill for finding models, and a rule that points the agent to the `ui://fdc/status` view. The bundle passes FDC's offline checks but hasn't been confirmed inside Antigravity yet.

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
config_path = "~/.gemini/config/mcp_config.json"
binary = "antigravity"

[env_injection]

[config_transform]
kind = "mcp_server"
path = "~/.gemini/config/mcp_config.json"
```

</details>
