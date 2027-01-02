---
title: Claude Code
description: Configure and verify the Claude Code integration for FDC.
---

Use **Claude Code** with a model running on your machine or shared through FDC.

<a id="start-a-session"></a>

## Quick start (zero config changes)

Install the `claude` executable and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context).

```sh
fdc run claude-code
```

FDC opens Claude Code with a local API URL and a temporary key for the session. Select your deployed model by its public name.

<a id="opt-in-to-a-config-write"></a>

## Save it permanently (optional)

Save the model name and API address in `~/.claude/settings.json`. Replace `my-model` with your model's public name. Use the same local port when you save the settings and start Claude Code.

```sh
fdc init --integration claude-code --write-config --model my-model --port 8765
fdc run claude-code --port 8765
```

The first command prints the settings FDC wrote. The second opens Claude Code with those settings and supplies a temporary key.

<a id="roll-back-managed-fields"></a>

Use this command to restore the previous model and API address.

```sh
fdc integrations rollback claude-code
```

Look for `Managed settings restored`. If a setting changed after FDC wrote it, see [config recovery](/fdc-cli/integrations/#recover-a-config-edit).

If you set `CLAUDE_CONFIG_DIR`, FDC saves to `settings.json` in that directory and passes the variable to Claude Code.

## Add the FDC plugin

The native plugin gives Claude Code FDC's [MCP server](/fdc-cli/integrations/mcp-stdio/) and seven skills. It needs FDC v0.4.3 or later.

First, [build a local marketplace folder](/fdc-cli/integrations/#build-a-local-marketplace). Then add it and install the plugin:

```sh
claude plugin marketplace add "$HOME/fdc-marketplace"
claude plugin install fdc@fdc-official-marketplace
```

Look for `Successfully installed plugin`. To try the plugin for one session instead, pass its folder when you start Claude Code:

```sh
claude --plugin-dir "$HOME/fdc-marketplace/integrations/claude-code"
```

| Skill | What it does |
| --- | --- |
| `/fdc:models` | Shows your models and routes, and which are ready |
| `/fdc:fit` | Checks whether a model fits at the context length you want |
| `/fdc:stats` | Reports what's ready. With operator tools, it also covers workers and metrics. |
| `/fdc:diagnose` | Looks for what's holding a model or route back. It only reads, and finds more with operator tools. |
| `/fdc:watch` | Opens the [status App](/fdc-cli/integrations/mcp-stdio/#watch-your-cluster-in-the-status-app), or compares text snapshots if Claude Code can't show it |
| `/fdc:advise` | Summarizes tuning advice. Needs operator tools. |
| `/fdc:jobs` | Checks on background jobs, and submits or cancels one when you ask. Needs operator tools. |

Claude Code can use the first four on its own. The last three run only when you type them. The plugin's server is read-only, so add a second server for the operator tools:

```sh
claude mcp add --scope user fdc-operator -- fdc mcp stdio --allow-operator-tools
```

You still [approve each job](/fdc-cli/integrations/mcp-stdio/#approve-each-job) before FDC submits or cancels it.

To remove the plugin, run `claude plugin uninstall fdc@fdc-official-marketplace`.

The plugin passes Claude Code `2.1.358`'s strict validator, installs, and registers its tools. It's licensed under Apache-2.0 or MIT.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a request to your model API using the same format as Claude Code.

```sh
fdc doctor --integration claude-code --live --model my-model
```

Look for `Streaming tool call received`. To check Claude Code itself, send a prompt from the session you opened above.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without writing settings, run `fdc init --integration claude-code`.

Claude Code uses the Anthropic Messages API. FDC gives Claude Code a local URL through `ANTHROPIC_BASE_URL` and a temporary key through `ANTHROPIC_API_KEY`. Claude Code adds the API path to the base URL.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "claude-code"
display_name = "Claude Code"
category = "harness"
protocol = "anthropic_messages"
live_probe_fixture = "claude-messages-tool-turn.json"
rollback_fields = ["env.ANTHROPIC_BASE_URL", "model"]

[detection]
config_path = "~/.claude"
binary = "claude"

[env_injection]
ANTHROPIC_BASE_URL = "loopback_origin"
ANTHROPIC_API_KEY = "session_token"

[config_transform]
kind = "claude_settings"
path = "~/.claude/settings.json"
```

</details>
