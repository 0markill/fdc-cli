---
title: Custom plugins
description: Write and manage a schema v1 integration manifest.
---

Write a plugin to connect another client to FDC. An `integration.toml` file tells FDC how to start your client and which connection settings to pass to it.

## Write the manifest

Start with a shipped plugin for the API your client uses. For a client that uses OpenAI Chat Completions, save this example as `./candidate-plugins/local-client/integration.toml`.

```toml
schema_version = 1
id = "local-client"
display_name = "Local client"
category = "local-tools"
protocol = "openai_chat"
live_probe_fixture = "local-client-turn.json"
rollback_fields = []

[detection]
mode = "explicit"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```

This plugin starts your client with a local API address and temporary key. The client reads them from `OPENAI_BASE_URL` and `OPENAI_API_KEY`, and the connection lasts for that run.

- Give your plugin a unique `id` and a `category` so people can find it. Both start with a lowercase letter and use lowercase letters, digits, or hyphens. Keep each name at 32 characters or fewer.
- Set `protocol` to the API your client speaks. Choose `openai_responses` for OpenAI Responses, `openai_chat` for Chat Completions, `anthropic_messages` for Anthropic Messages, or `mcp_stdio` for MCP over standard input and output.
- Set `detection` to `mode = "explicit"` to have users select the plugin by ID. If you declare a binary instead, FDC can look for it on PATH without launching it.
- Use the environment variable names and value sources from the schema. Choose a built-in `config_transform`. If it writes client settings, copy the exact list of fields it can undo into `rollback_fields`.
- Leave out variables that change how programs load or run. FDC refuses a manifest that sets names such as `PATH`, `HOME`, `NODE_OPTIONS`, `HTTPS_PROXY`, or anything starting with `LD_`. Builds newer than v0.4.2 also refuse `CODEX_HOME`, `CLAUDE_CONFIG_DIR`, `DSH_HOME`, and `DEEPSEEK_PROVIDER`, which FDC manages for its own integrations.
- For `live_probe_fixture`, give a JSON filename without directories or use `mcp-initialize`. The HTTP doctor check chooses its request from the protocol. The filename serves as metadata.

Validate the parsed TOML against the [version 1 manifest schema](https://github.com/0markill/fdc-cli/blob/main/plugins/schema/integration-manifest.v1.json). FDC also checks the manifest when it loads the plugin.

A manifest only describes a connection. FDC never runs your client while it lists, detects, or inspects plugins. It starts your client when you use `fdc run`.

## Install and test

Preview the manifest from your working directory before you install it.

```sh
fdc --plugin-dir ./candidate-plugins integrations inspect local-client
```

FDC prints the plugin name, ID, category, protocol, and the client settings it can change.

When you're ready, install the plugin and list its category to confirm it shows up.

```sh
fdc integrations install ./candidate-plugins/local-client/integration.toml
fdc integrations list --category local-tools
```

Look for `Installed local-client` followed by the listing for `Local client`. You can pass the manifest file or its containing directory. Pick an unused plugin ID.

[Connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context), then launch your client through the plugin. Replace `./my-client` with the command that starts your client.

```sh
fdc run --integration local-client -- ./my-client
```

FDC starts your client and passes it the connection settings from the manifest. Send a prompt in your client to check the connection.

## Update or remove your plugin

After you edit your manifest, update the installed copy. Keep the same plugin ID.

```sh
fdc integrations update ./candidate-plugins/local-client/integration.toml
```

FDC replaces your installed manifest and reports `Installed local-client`.

If your plugin saved client settings, use `fdc integrations rollback local-client` first to restore them. Then remove the installed manifest.

```sh
fdc integrations remove local-client
```

FDC reports `Integration removed` and deletes `~/.fdc/plugins/local-client/integration.toml`.

## Share your plugin

Send people the manifest file, and they can install it with `fdc integrations install`. Manifests aren't signed, so ask them to read it first. FDC's own [marketplace catalog](/fdc-cli/integrations/#build-a-local-marketplace) isn't signed yet either.
