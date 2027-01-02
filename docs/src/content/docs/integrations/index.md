---
title: Integrations
description: Connect coding tools, IDEs, MCP clients, and SDKs to FDC, and see what's been tested with each one.
---

Use FDC with the coding tools and SDKs you already know. You can try a connection for one session, then save the settings if your client supports it.

## Find an integration

Pick your tool and follow its quick start.

| Tool | Plugin ID | Category | Native bundle | How it's been tested |
| --- | --- | --- | --- | --- |
| [Claude Code](/fdc-cli/integrations/claude-code/) | `claude-code` | `harness` | Plugin | Live with `2.1.358` |
| [Codex](/fdc-cli/integrations/codex/) | `codex` | `harness` | Plugin | Live with `0.180.0` |
| [DeepSeek Harness](/fdc-cli/integrations/deepseek-harness/) | `deepseek-harness` | `harness` | Cordis plugin | Live with `0.2.1-rc.2`. The bundle installs, but [its tools don't load yet](/fdc-cli/integrations/deepseek-harness/#add-the-fdc-bundle). |
| [OpenCode](/fdc-cli/integrations/opencode/) | `opencode` | `harness` | Local plugin | Offline only |
| [DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/) | `deepseek-cli` | `harness` | None | Offline only, pinned to `0.8.35` |
| [Antigravity](/fdc-cli/integrations/antigravity/) | `antigravity` | `ide` | Local plugin | Offline only |
| [Other MCP clients](/fdc-cli/integrations/mcp-stdio/) | `mcp-stdio` | `mcp` | Reference `server.json` | Not published in the MCP Registry |
| [OpenAI SDK](/fdc-cli/integrations/openai-sdk/) | `openai-sdk` | `sdk` | Python and TypeScript examples | Offline only |
| [Anthropic SDK](/fdc-cli/integrations/anthropic-sdk/) | `anthropic-sdk` | `sdk` | Python and TypeScript examples | Offline only |

**Live** means the bundle was installed in that version of the app on macOS. **Offline only** means the files pass FDC's own checks, but nobody has confirmed them inside the app yet.

:::note[What's in v0.4.2]
v0.4.2 includes every plugin in this table except DeepSeek Harness. The native bundles are on FDC's `main` branch and ship in the next CLI release.
:::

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

To connect another client, [write your own plugin](/fdc-cli/integrations/custom-plugins/).

## Plugins and native bundles

FDC has two kinds of integration files, and you can use either one or both.

| | Plugin | Native bundle |
| --- | --- | --- |
| Where it lives | `plugins/<id>/integration.toml` | `integrations/<name>/` |
| Who reads it | FDC | Your client |
| What it does | Tells FDC how to start your client and connect it to your models | Adds FDC's [MCP server](/fdc-cli/integrations/mcp-stdio/), and skills where the client supports them |
| How you use it | `fdc run <id>` | Install it with the client's own plugin command |

Plugins only describe a connection. FDC never runs a program while it lists, detects, or inspects them. Use `fdc run` to chat with an FDC model, and add a bundle if you also want the agent to look up models and check fit.

## Build a local marketplace

There's no public FDC marketplace to add yet, and the bundles aren't in the v0.4.2 download. If you have a checkout of the engine source (`0markill/fdc`) at `d0d60c42` or later, you can build a local one with Python 3.11 or later:

```sh
cd /path/to/fdc
python3 packaging/marketplace_sync.py --out-dir "$HOME/fdc-marketplace"
```

The command prints nothing when it succeeds. The new folder has every plugin and bundle, plus the index files that Claude Code and Codex read. Choose a folder that's new or empty. The script refuses a path that contains `..`, a symlink (such as `/tmp` on macOS), or a folder named `fdc-cli`.

Then install the bundle for [Claude Code](/fdc-cli/integrations/claude-code/#add-the-fdc-plugin), [Codex](/fdc-cli/integrations/codex/#add-the-fdc-plugin), or [DeepSeek Harness](/fdc-cli/integrations/deepseek-harness/#add-the-fdc-bundle).

:::caution[The marketplace isn't signed]
FDC's release downloads are signed with Ed25519. The marketplace catalog and its Claude Code and Codex index files aren't signed yet, and nothing stops an older copy from replacing a newer one. Install from a folder you built yourself or got from someone you trust.
:::
