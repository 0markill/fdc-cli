---
title: Quickstart
description: Start one FDC host, deploy a local GGUF and connect a client.
---

Once the host bundle, etcd and a small instruction-tuned GGUF are available, use this sequence to get from a local host to a live tool-call probe. The control plane uses etcd for authority, so start etcd at the endpoint in your control configuration first.

## 1. Install and preview the host

On macOS or Linux, install the CLI and host component together. For Windows or a package manager, use [installation](/fdc-cli/getting-started/installation/).

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
fdc host preview --compare
```

The current preview reports logical CPUs and requests measured worker reports for a backend comparison. Use `fdc status` and `fdc host status` after startup to inspect connected workers and deployment readiness.

| Example hardware | First experiment |
| --- | --- |
| 16 GB RAM | Start with a small quantized GGUF such as Qwen2.5-1.5B-Instruct. Keep the context modest and leave memory for the OS, worker and request state. |
| 32 GB Apple Silicon, such as M1 Max, or a desktop GPU host | Try a quantized 7B/8B-class instruction model. Compare the worker’s reported ready placement with the actual capacity available to Metal or the discrete GPU and host RAM. |
| 64 GB or more | Evaluate a larger quantized artifact or additional concurrent requests. Check disk budget, context length and KV cache separately. |
| Artifact larger than available RAM | Use a compatible worker and model that qualify for bounded SSD streaming. Check preflight and readiness for that specific model and backend. |

These examples are starting points. Admission depends on the actual artifact, backend, context, concurrency and available resources.

## 2. Start the cell

From the host payload directory, use `config/host.toml` with its neighboring control, worker, policy and bootstrap deployment configs. When using the script installer’s default Unix prefix, the host payload is under `~/.local/bin/components/host/`. The supplied templates contain development endpoints and placeholder model identity fields. Set the actual digest, size and sources for the bootstrap model before starting control. See [configuration](/fdc-cli/reference/configuration/).

In one terminal, leave the managed host running.

```sh
fdc create --config ./config/host.toml
```

In a second terminal, import the shipped operator profile into a new context. With the default template, the client connects to `http://127.0.0.1:7443`.

```sh
fdc --context local profile import --file ./config/fdcctl.toml
fdc context use local
fdc status
```

## 3. Deploy and wait for a ready group

Put the GGUF in the worker’s `models` artifact root. Fill the [flat CLI deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest) with actual artifact facts, a unique deployment ID and the public name `my-model`. If the control plane already bootstrapped that deployment, use its existing public name or choose a different ID and public name for this command.

```sh
fdc deploy --manifest ./model.toml --model ./model.gguf
fdc models
fdc status
```

Here `./model.gguf` resolves to `model.gguf` inside the worker’s configured `models` root. Wait for a ready group.

## 4. Launch a client and verify tool calling

The launcher requires an HTTPS upstream with a certificate trusted on the client host. For this loopback development cell, you can run Caddy in front of the template’s HTTP listener on port 8080. Save this as `Caddyfile` and use `caddy run --config ./Caddyfile` in a separate terminal.

```text
{
    auto_https disable_redirects
}

https://localhost:8443 {
    bind 127.0.0.1
    tls internal
    reverse_proxy 127.0.0.1:8080
}
```

If the local certificate is untrusted, install Caddy’s local CA into the host trust store using the [Caddy local HTTPS instructions](https://caddyserver.com/docs/automatic-https#local-https). Wire this origin to the active context on macOS or Linux.

```sh
(
  umask 077
  context_dir="$HOME/.fdc/contexts/local"
  printf '%s\n' 'https://localhost:8443' > "$context_dir/api-origin"
  printf '%s\n' 'local-development' > "$context_dir/api-token"
  chmod 600 "$context_dir/api-token"
)
```

The placeholder credential is for the loopback-only development listener. With an authenticated upstream, use its issued credential and keep the origin free of API paths such as `/v1`. See [integration setup](/fdc-cli/integrations/#connect-the-active-context).

Install Codex CLI or Claude Code separately, then run the command for your client.

```sh
fdc integrations detect
fdc run codex
# Or use the Anthropic-compatible client.
fdc run claude-code
```

Select the deployed public model name in the client. After exiting that client, verify the protocol against the same upstream. Use `claude-code` in place of `codex` for Messages.

```sh
fdc doctor --live --integration codex --model my-model
```

Success reports `Streaming tool call received`. For endpoint, readiness or protocol failures, follow [diagnostics](/fdc-cli/workloads-and-security/diagnostics-and-observability/).
