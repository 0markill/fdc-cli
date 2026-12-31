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
binary = "claude"

[env_injection]
ANTHROPIC_BASE_URL = "loopback_origin"
ANTHROPIC_API_KEY = "session_token"

[config_transform]
kind = "claude_settings"
path = "~/.claude/settings.json"
```

</details>
