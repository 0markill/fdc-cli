---
title: MCP server
description: Let an MCP client look up FDC models, check fit, and manage background jobs over stdio or HTTP.
---

Connect an **MCP client** to FDC so it can look up your models, check whether one fits, and, if you allow it, manage background jobs.

:::caution[Updating from v0.4.2 or earlier]
`fdc run mcp-stdio` is now read-only, so `submit_job` disappears from clients that use it. To keep submitting jobs, change the arguments to `["mcp", "stdio", "--allow-operator-tools"]`.
:::

<a id="start-a-session"></a>

## Quick start

Add FDC to your client's MCP settings. Many clients use this format:

```json
{
  "mcpServers": {
    "fdc": { "command": "fdc", "args": ["run", "mcp-stdio"] }
  }
}
```

Make sure your client can find `fdc` on its PATH. The client starts the server when it needs it and talks to it over standard input and output. It uses your [active context](/fdc-cli/networking-and-scale/contexts-and-profiles/), so there's no extra key to set up.

Claude Code and Codex also have [native bundles](/fdc-cli/integrations/#plugins-and-native-bundles) that add this entry for you.

<a id="verify-the-protocol"></a>

## Check that it works

```sh
fdc doctor --integration mcp-stdio --live
```

Look for `MCP initialize succeeded (local handler)`. This checks the server on your machine and doesn't contact your cluster.

To see what a client sees, send the server one message yourself:

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | fdc run mcp-stdio
```

The reply lists `list_models`, `list_routes`, and `preview_model`.

## What a client can do

By default, a client gets three read-only tools. `--allow-operator-tools` turns on the rest.

| Tools | What they're for | Available |
| --- | --- | --- |
| `list_models`, `list_routes`, `preview_model` | See which models and routes are ready, and check whether a model fits at a context length | Always |
| `cluster_status`, `list_adapters`, `explain_placement` | See worker and adapter state, and why a deployment was placed where it was | With `--allow-operator-tools` |
| `list_workers`, `worker_status` | List workers and look at one in detail. Its rates are estimates of what the worker can do, not live throughput. | With `--allow-operator-tools` and an operator identity |
| `list_deployments`, `deployment_status`, `scheduler_status`, `list_supply`, `observability_status` | Check deployments, scheduling, available capacity, and whether metrics, traces, and logs are on | With `--allow-operator-tools` and an operator identity |
| `advise`, `list_jobs`, `job_status`, `submit_job`, `cancel_job` | Read tuning advice and manage [deadline jobs](/fdc-cli/workloads-and-security/deadline-jobs/) | With `--allow-operator-tools` and an operator identity |

The flag doesn't grant any new access. Your cluster checks your certificate on every call, and the server lists only the tools your identity can use. If you pass the flag and still see three tools, check that the cluster is reachable and that your context has operator access.

Clients can also use:

- **Resources** `fdc://models` and `fdc://routes`, the same lists as JSON. Operators also get `fdc://status`, `fdc://deployments`, and `fdc://workers`.
- **Prompts** `fdc_check_fit` and `fdc_advise`, which point the model at the right tools. Operators also get `fdc_stats`, `fdc_diagnose`, `fdc_capacity`, and `fdc_watch`.
- **The status App**, described next.

## Watch your cluster in the status App

If your client supports MCP Apps, open `ui://fdc/status` to see your cluster without leaving the chat. It only reads, so it can't submit or cancel a job.

| View | What it shows |
| --- | --- |
| **Overview** | Readiness totals such as `3 of 4 ready`, without model names |
| **Deployments** | Ready, preparing, retiring, and failed groups for each deployment, and what's blocking it |
| **Workers** | Each worker, its CPU cores, and whether it's draining. For more on one, ask the agent to run `worker_status`. |
| **Diagnostics** | Whether metrics, traces, and logs are on, and FDC's tuning advice |

The last three views need the operator tools below. Without them, you see the Overview and a note that fleet details require operator access.

Choose **Refresh** to update once, or **Auto** to update every 5 seconds until you choose **Pause**. Auto slows down after a failed update and pauses while the App is hidden. These buttons work only if your client lets Apps call server tools.

The App runs in a sandbox, loads nothing from the network, and only allows its own script to run. In a terminal, [`fdc status --watch`](/fdc-cli/reference/cli/#fdc-status) gives you a similar summary.

## Allow cluster and job tools

Use `fdc mcp stdio` with the flag. `fdc run mcp-stdio` always stays read-only.

```json
{
  "mcpServers": {
    "fdc-operator": { "command": "fdc", "args": ["mcp", "stdio", "--allow-operator-tools"] }
  }
}
```

This needs a context with a client certificate, like the one `fdc create` sets up.

### Approve each job

`submit_job` and `cancel_job` wait for you to approve that exact operation. FDC asks in the terminal the server runs in, and shows your identity, the context, and the details that matter: deployment, deadline, retention, privacy, operation ID, and the input's SHA-256. Type the phrase it prints, such as `APPROVE 1a2b3c4d`.

Each approval works once and expires after two minutes. If anything about the job changes, FDC refuses it and you approve again. Cancelling the request in your client closes the prompt.

Some clients have no terminal to ask in, such as an IDE. If yours can show MCP forms (form elicitation in `2026-07-28`), add `--trust-elicitation`:

```sh
fdc mcp stdio --allow-operator-tools --trust-elicitation
```

FDC then sends a yes/no form through the client. The form never asks for a secret.

:::caution
`--trust-elicitation` means FDC believes the client when it says you approved. Use it only with a client that shows you the form and waits for your answer.
:::

Without a terminal or a trusted form, FDC refuses the operation with `-32010`.

## Serve MCP over HTTP

Use `fdc mcp serve` when your client connects to a URL. It runs on macOS and Linux, and your client has to support MCP `2026-07-28`. Older clients can use stdio, which also supports `2025-06-18`.

### 1. Create a token file

The token file ties a random token to the client certificate in your active context. This creates one for the read-only tools:

```sh
cert="$HOME/.fdc/contexts/$(fdc context show)/client-cert.pem"
digest=$(openssl x509 -in "$cert" -outform DER | openssl dgst -sha256 -r | cut -d' ' -f1)
token=$(openssl rand -base64 32 | tr '+/' '-_' | tr -d '=')
(umask 077 && printf 'discovery:tls:%s %s\n' "$digest" "$token" > "$HOME/.fdc/mcp.token")
```

The file has one line, `ROLE:tls:<certificate-sha256> <token>`. It has to belong to you with mode `0600`, which `umask 077` takes care of for a new file. Write `operator` in place of `discovery` if you plan to start the server with `--allow-operator-tools`. The role and the flag have to match.

### 2. Start the server

```sh
fdc mcp serve --token-file "$HOME/.fdc/mcp.token"
```

The server listens at `http://127.0.0.1:8765/mcp` and prints nothing while it runs. If you already use port 8765 for a saved client setup, choose another with `--bind 127.0.0.1:8780`.

### 3. Send a request

From another terminal, list the tools. This reads the token from the file so it stays out of your shell history and process list.

```sh
printf 'header = "Authorization: Bearer %s"\n' "$(cut -d' ' -f2 "$HOME/.fdc/mcp.token")" |
  curl --config - http://127.0.0.1:8765/mcp \
    -H 'Content-Type: application/json' \
    -H 'MCP-Protocol-Version: 2026-07-28' \
    -H 'Mcp-Method: tools/list' \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
```

Look for the same three tools. In your MCP client, set the URL to `http://127.0.0.1:8765/mcp` and use the part of the line after the space as the bearer token.

### Good to know

- **Everyone with the token acts as you.** One server uses one identity, the certificate in your context. The token itself stays on this machine and is never sent to your cluster.
- **A new certificate needs a new token file.** Certificates from `fdc create` last 24 hours by default. When yours is replaced, create the token file again and restart the server.
- **Use the exact address.** If you bind to `127.0.0.1:8765`, a request to `localhost:8765` gets a `403`.
- **Browser apps need permission.** Add `--allow-origin https://app.example.com` for each site that may call the server. Plain `http` origins are accepted only on loopback.
- **Jobs need a trusted form.** HTTP has no terminal to ask in, so `submit_job` and `cancel_job` work only with both `--allow-operator-tools` and `--trust-elicitation`.

To accept connections from other machines, bind a specific address and add a certificate:

```sh
fdc mcp serve --bind 192.0.2.10:8765 --tls-cert ./mcp.crt --tls-key ./mcp.key \
  --token-file "$HOME/.fdc/mcp.token"
```

Clients connect to that same address and port, so the certificate has to cover the IP. Use a port other than 443, because clients leave that one out of the host they send. The key file needs mode `0600`. FDC won't listen on another address without TLS, and it doesn't accept `0.0.0.0`.

See [every flag in the CLI reference](/fdc-cli/reference/cli/#fdc-mcp).

## Follow jobs as MCP tasks

Clients that support Tasks in MCP `2026-07-28` get a task back from `submit_job` and can follow it with `tasks/get`. The task is the same durable job you see in `fdc job list`, so it survives a client restart.

| Job state | Task status | What you get |
| --- | --- | --- |
| Queued or running | `working` | |
| Completed | `completed` | The model's output |
| Cancelled | `cancelled` | |
| Failed, expired, or outcome unknown | `completed` | A result with `isError: true`, plus the exact state and reason |

- FDC never retries a job that failed for you. With `outcome_unknown`, the work may have run, so check before you submit it again.
- FDC checks the output's length, order, and SHA-256 before returning it, and returns only UTF-8 text. The MCP server adds no size limit of its own.
- `tasks/update` succeeds without changing anything, because a running job never waits for input.
- Over stdio, `tasks/cancel` asks for approval in the terminal. Over HTTP, use the `cancel_job` tool instead. If the job changes after you approve, the cancel is refused.
- `tasks/list` and `tasks/result` aren't supported. Use `list_jobs` to find a job and `tasks/get` for its result.

## Fix an error

| Error | HTTP status | What to do |
| --- | --- | --- |
| `-32022` Unsupported protocol version | 400 | Use a version from `data.supported`. `data.requested` shows what your client sent. |
| `-32021` Tasks client capability required | 400 | Have the client declare the capability in `data.requiredCapabilities`. |
| `-32602` Invalid parameters | 400 | Check the arguments. `2026-07-28` requests also need `clientCapabilities` in `_meta`. |
| `-32600` Invalid request | 400 | Send a valid JSON-RPC 2.0 request with an `id`. |
| `-32020` Invalid MCP headers or body | 400 | Make `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` match the body. `initialize` works only over stdio. |
| `-32601` Unknown method | 404 | Use a method listed on this page. |
| `-32010` Unauthorized | 200 | Check your role, the operator flag, and whether the approval was accepted in time. |
| `-32003` FDC operation unavailable | 200 | Run `fdc status` to check the connection to your cluster. |

Over HTTP, `401` means the token is wrong, and `403` means the host or origin doesn't match.

<a id="config-and-rollback"></a>

## Details & plugin manifest

FDC doesn't edit MCP client settings for this plugin, so config writes (`fdc init --integration mcp-stdio --write-config`) and rollback are unavailable. To undo the setup, remove the entry from your client. For automatic registration in Antigravity, use the [Antigravity plugin](/fdc-cli/integrations/antigravity/).

The bundle folder `integrations/mcp` has a `server.json` in the MCP Registry's `2025-12-11` format. It's there for reference. FDC isn't published in the registry, the token path in the file is a placeholder, and it contains no credentials.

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
