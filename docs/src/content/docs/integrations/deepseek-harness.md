---
title: DeepSeek Harness
description: Use your FDC models in DeepSeek Harness (dsh), and add the FDC bundle to a profile.
---

Use **DeepSeek Harness** (`dsh`) with your local or shared FDC models.

:::note[Newer than v0.4.2]
This integration is on FDC's `main` branch and ships in the next CLI release. The v0.4.2 download doesn't include it.
:::

## Check which DeepSeek tool you have

Two different tools use the DeepSeek name, and each has its own FDC integration.

| | DeepSeek Harness | DeepSeek TUI |
| --- | --- | --- |
| Command | `dsh` | `deepseek` |
| FDC integration | `deepseek-harness` | [`deepseek-cli`](/fdc-cli/integrations/deepseek-cli/) |
| Version | Built for `0.2.1-rc.2` | Exactly `0.8.35` |
| How it finds your model | A provider you add to a `dsh` profile | Settings FDC passes in for the session |
| Native bundle | Yes | No |

<a id="start-a-session"></a>

## Quick start

Install `dsh` and [connect FDC to your model API](/fdc-cli/integrations/#connect-the-active-context).

`dsh` chooses its model from your profile, so tell it about FDC once. Save this as `fdc-provider.yml`, and replace both copies of `my-model` with your model's public name.

```yaml
- id: llm-pi-ai
  config:
    providers:
      fdc:
        displayName: FDC
        api: openai-completions
        apiKeyEnv: OPENAI_API_KEY
        baseURL: !!js process.env.OPENAI_BASE_URL
        models:
          - id: my-model
- id: agent-default-model
  config:
    provider: fdc
    model: my-model
```

The file holds no secrets. `dsh` reads the address and temporary key that FDC sets for each session, so you don't need to fix a port either.

Ask for one answer to check the connection:

```sh
fdc run --integration deepseek-harness -- dsh headless --patch ./fdc-provider.yml "Say hello"
```

Your model's reply prints in the terminal. To open the web app with the same model, run:

```sh
fdc run --integration deepseek-harness -- dsh web --patch ./fdc-provider.yml
```

`dsh` always needs a profile name, such as `headless` or `web`. Without one, it stops with `--profile <name> is required`.

## Add the FDC bundle

The bundle adds FDC's [MCP server](/fdc-cli/integrations/mcp-stdio/) to a `dsh` profile, so the agent can look up your models and check whether one fits. It doesn't change which model `dsh` talks to.

:::caution[The FDC tools don't load yet]
At commit `d0d60c42`, `dsh` `0.2.1-rc.2` installs the bundle and starts the FDC server, then rejects its tool list. FDC's reply leaves out two fields that MCP `2026-07-28` requires, `ttlMs` and `cacheScope`. `dsh` warns `1 entry did not activate` and carries on without the FDC tools. Chatting with your model through the quick start above isn't affected.
:::

You need `pnpm` on your PATH, because `dsh` uses it to manage plugins. [Build a local marketplace folder](/fdc-cli/integrations/#build-a-local-marketplace), then add the bundle to the profile you use:

```sh
dsh plugin --profile web add "$HOME/fdc-marketplace/integrations/deepseek-harness"
dsh --profile web --dump-config
```

Look for `@fdc/deepseek-harness` near the end of the output. `dsh` links to the folder instead of copying it, so leave it where it is.

The bundle is a small Cordis plugin. Its `cordis.patch.yml` adds one entry named `fdc`, which uses `@deepseek-ai/dsh-mcp-client` to start `fdc run mcp-stdio`. Once the tools load, they're named `mcp__fdc__list_models`, `mcp__fdc__list_routes`, and `mcp__fdc__preview_model`.

To remove it:

```sh
dsh plugin --profile web remove @fdc/deepseek-harness
```

<a id="config-and-rollback"></a>

## Save it permanently (optional)

Keep `fdc-provider.yml` and pass it with `--patch` each time. FDC doesn't edit your `dsh` profiles, so config writes (`fdc init --integration deepseek-harness --write-config`) and rollback are unavailable for this plugin.

If you set `DSH_HOME`, FDC passes it through so `dsh` finds your usual profiles.

<a id="verify-the-protocol"></a>

## Check that it works

Use the public name of a model that can stream a tool call. The check sends a Chat Completions request directly to your model API.

```sh
fdc doctor --integration deepseek-harness --live --model my-model
```

Look for `Streaming tool call received`. To check `dsh` itself, run the headless example above.

<a id="child-process-environment"></a>

## Details & plugin manifest

To preview the integration without launching anything, run `fdc init --integration deepseek-harness`.

FDC sets `OPENAI_BASE_URL` to a local URL ending in `/v1` and puts a temporary key in `OPENAI_API_KEY`.

<a id="shipped-manifest"></a>

<details><summary>View plugin manifest (integration.toml)</summary>

```toml
schema_version = 1
id = "deepseek-harness"
display_name = "DeepSeek Harness"
category = "harness"
protocol = "openai_chat"
live_probe_fixture = "deepseek-chat-tool-turn.json"
rollback_fields = []

[detection]
binary = "dsh"

[env_injection]
OPENAI_BASE_URL = "loopback_v1"
OPENAI_API_KEY = "session_token"

[config_transform]
kind = "session_only"
```

</details>
