---
title: Integrations
description: Discover client plugins and choose session-only or opt-in persistent configuration.
---

FDC selects a manifest, launches your client, and injects per-session settings into that child process. HTTP integrations use a loopback listener with a short-lived session token. MCP stdio uses a local process and standard input/output.

## Find an integration

```sh
fdc integrations list
fdc integrations list --category sdk
fdc integrations detect --category harness
fdc integrations inspect codex
fdc --plugin-dir ./plugins integrations list
```

FDC looks for `plugins/` beside the executable, falling back to the repository plugin directory in debug builds where available. It also searches `~/.fdc/plugins` when present. Repeat the global `--plugin-dir` flag for explicit paths. An explicit list replaces the default search paths. Passive detection checks declared binaries on PATH without running them. A module declaration identifies an SDK, but the current detector only recognizes binaries. Use an explicit integration ID for SDK and stdio sessions. Categories derive from loaded manifests.

| Category | Shipped integrations |
| --- | --- |
| `harness` | [Codex](/fdc-cli/integrations/codex/), [Claude Code](/fdc-cli/integrations/claude-code/), [OpenCode](/fdc-cli/integrations/opencode/), [DeepSeek TUI](/fdc-cli/integrations/deepseek-cli/) |
| `ide` | [Antigravity](/fdc-cli/integrations/antigravity/) |
| `mcp` | [MCP stdio](/fdc-cli/integrations/mcp-stdio/) |
| `sdk` | [OpenAI SDK](/fdc-cli/integrations/openai-sdk/), [Anthropic SDK](/fdc-cli/integrations/anthropic-sdk/) |

The marketplace catalog lists channels for `claude-code`, `codex`, `antigravity` and `mcp-directory`. The shipped plugin inventory includes all eight integrations.

## Connect the active context

For HTTP integrations, FDC reads `api-origin` and `api-token` in `~/.fdc/contexts/<context>/`. Set the origin without `/v1` and supply the upstream credential in the private token file. The plugin expands `loopback_origin` as `http://127.0.0.1:<port>` and `loopback_v1` with `/v1` appended. The launcher maps the child’s session token to the upstream credential.

```sh
fdc doctor --integration codex --live --model my-model
```

A live HTTP probe requires the integration ID, a configured upstream and the public name of a model capable of streaming a tool call. For MCP, use the [stdio handshake](/fdc-cli/integrations/mcp-stdio/#verify-the-protocol).

## Recover a config edit

The journal at `~/.fdc/rollback/<id>.json` records the managed values before and after the write. FDC refuses a second write while a journal exists. Rollback restores those fields only when their current values match the recorded managed values. If another program changed a managed value, merge the saved plan manually or restore the recorded value before retrying rollback.

[Author a plugin](/fdc-cli/integrations/custom-plugins/) to add another client that fits one of the supported protocols.
