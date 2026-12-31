---
title: Integrations
description: Discover client plugins and choose session-only or opt-in persistent configuration.
---

Use FDC with the coding tools and SDKs you already know. You can try a connection for one session, then save the settings if your client supports it.

## Find an integration

Pick your tool and follow its quick start.

| What you use | Integrations |
| --- | --- |
| Coding tools (`harness`) | [Codex](/fdc-cli/integrations/codex/), [Claude Code](/fdc-cli/integrations/claude-code/), [OpenCode](/fdc-cli/integrations/opencode/), [DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/) |
| IDEs (`ide`) | [Antigravity](/fdc-cli/integrations/antigravity/) |
| MCP clients (`mcp`) | [MCP stdio](/fdc-cli/integrations/mcp-stdio/) |
| Python SDKs (`sdk`) | [OpenAI SDK](/fdc-cli/integrations/openai-sdk/), [Anthropic SDK](/fdc-cli/integrations/anthropic-sdk/) |

To see what FDC can launch or help you set up, list the plugins it loaded.

```sh
fdc integrations list
```

Each row shows the category, plugin ID, and display name. To list just the SDKs, filter by category.

```sh
fdc integrations list --category sdk
```

To see which supported coding tools are already on your PATH, use detection.

```sh
fdc integrations detect --category harness
```

FDC looks up executables without running them. For SDK or stdio sessions, choose the integration by ID. To see one plugin's connection type and the settings it can change, inspect it by name.

```sh
fdc integrations inspect codex
```

## Connect the active context

Your active context is the saved connection FDC uses for the current command. For HTTP clients, give that context the address and key for your model API.

In `~/.fdc/contexts/<context>/`, put the HTTPS address in `api-origin` and the API credential in the private `api-token` file. Use just the scheme, host, and optional port for the address, such as `https://localhost:8443`. For an example that sets up both files, see the [FDC quickstart](/fdc-cli/getting-started/quickstart/).

When you run an HTTP client through FDC, it connects to a temporary server on your machine at `http://127.0.0.1:<port>`. FDC gives the client a short-lived key and uses the original credential to talk to your model API. Plugins call the local address `loopback_origin` and the same address with `/v1` appended `loopback_v1`.

Once your model API is set up, check that a deployed model can stream a tool call. Replace `my-model` with its public name.

```sh
fdc doctor --integration codex --live --model my-model
```

Look for `Streaming tool call received`. If your client uses MCP over standard input and output, use the [stdio handshake](/fdc-cli/integrations/mcp-stdio/#verify-the-protocol).

## Recover a config edit

When you ask FDC to save client settings, it records the old and new values in `~/.fdc/rollback/<id>.json`. Roll back the existing edit before asking FDC to write settings for that plugin again.

Rollback restores the fields FDC changed when they still match the recorded new values. If you or another app changed one of those fields, use the saved values to merge the edit by hand. You can also restore the value FDC originally wrote and retry the rollback command.

## Where FDC looks for plugins

FDC looks for a `plugins/` directory next to the executable and for user plugins in `~/.fdc/plugins`. If the directory next to the executable is missing, debug builds also look in the repository's `plugins/` directory when it exists.

To try a different plugin directory, point FDC at it directly.

```sh
fdc --plugin-dir ./plugins integrations list
```

This lists plugins from the specified directory. You can repeat the directory flag to search multiple locations. These paths replace the default search locations.

FDC ships the eight integrations listed above. The marketplace catalog has channels for `claude-code`, `codex`, `antigravity`, and `mcp-directory`. To connect another client, [write your own plugin](/fdc-cli/integrations/custom-plugins/).
