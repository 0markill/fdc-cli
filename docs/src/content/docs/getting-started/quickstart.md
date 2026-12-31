---
title: Quickstart
description: Start one FDC host, deploy a local GGUF and connect a client.
---

Run a model on your computer and connect Codex CLI or Claude Code to it. You’ll use one host to take requests and run the model.

## 1. Install and preview the host

On macOS or Linux, install the CLI with the host package. The host package adds two programs: control takes requests and the worker runs the model. The installer prints where it put them. For Windows and package-manager options, see [installation](/fdc-cli/getting-started/installation/).

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
```

If the installer asks you to add its directory to PATH, follow that prompt before running `fdc`.

To see what the CLI can tell about this computer before the worker starts, run the host preview. It reports your logical CPU count. The comparison needs measurements from a running worker.

```sh
fdc host preview --compare
```

Have a small instruction-tuned model in GGUF format ready. GGUF is a model file your worker can load. Choose a compact version and check that it supports tool calls if you want to run the final check. A CPU and RAM are enough for a model that fits. GPU memory (VRAM) can speed it up. Compatible workers can also read model weights from an SSD as needed.

You’ll also need etcd to store the cluster’s records and Caddy to give the local model API a trusted HTTPS address. Install Codex CLI or Claude Code separately.

<a id="2-start-the-cell"></a>
## 2. Start the cluster

Here your cluster is just your control service and worker on one computer. Start etcd in its own terminal and leave it running. The supplied control config expects it at `http://127.0.0.1:2379`.

In a second terminal, change to the host package directory. The first line uses the default install location. These commands create the model and cache directories and give the worker a private key to identify itself. If the worker already has a key, it keeps it.

```sh
cd ~/.local/bin/components/host/
mkdir -p models
(
  umask 077
  mkdir -p state/artifact-cache
  if [ ! -e state/worker-peer.key ]; then
    (set -C; head -c 32 /dev/urandom > state/worker-peer.key)
  fi
)
```

1. Put your GGUF file at `models/model.gguf`. This is the file the default worker config points to.
2. In `config/deployment.toml`, set `public_model_name` to `"my-model"`. This is the name you’ll use in your client.
3. Fill in the actual revision, SHA-256 digest, and byte length in the `[model]` and `[tokenizer]` sections. If the GGUF contains its tokenizer, use the same values and source in both sections.

To get the file’s digest and size, run these commands. The first prints the checksum before the filename. On Linux, you can also use `sha256sum models/model.gguf`. The second command prints the byte count.

```sh
shasum -a 256 models/model.gguf
wc -c < models/model.gguf
```

Run the host runner (`./fdcctl`) from the host package. It starts and watches the control and worker programs next to it. Leave this terminal open while you use FDC.

```sh
./fdcctl --config ./config/host.toml host run
```

If your distribution puts the control and worker executables beside `fdc`, you can also run `fdc create --config ./config/host.toml`. Use the same host configuration and its neighboring control, worker, policy, and startup model files. [See the configuration guide](/fdc-cli/reference/configuration/).

## 3. Deploy and wait for a ready group

Open another terminal in the host package directory. A context is a saved connection. Import the supplied profile as `local` so the CLI can reach control at `http://127.0.0.1:7443`.

```sh
fdc --context local profile import --file ./config/fdcctl.toml
fdc context use local
fdc status
```

On later runs, select the same context and skip the import. Once the worker connects, `fdc status` shows it and reports the number of ready groups. Wait until the model has at least one ready group. Run `fdc models` to list deployments or `fdc host status` to see worker details.

### Add another deployment

The model you named in step 2 loads at startup. To add a separate deployment, give it a new ID and public name in a [flat CLI deployment manifest](/fdc-cli/models/deploying-models/#write-a-flat-deployment-manifest). The example below adds a deployment using the GGUF you already copied. The path `./model.gguf` is relative to the worker’s `models` directory.

```sh
fdc deploy --manifest ./model.toml --model ./model.gguf
fdc models
fdc status
```

Look for the new deployment in the model list and wait for a ready group before using it.

## 4. Launch a client and verify tool calling

FDC launches your coding tool with a connection to the model API. The launcher needs an HTTPS address it can trust. The local control config serves HTTP on port 8080, so use Caddy to give it an HTTPS address on the same machine.

Save this as `Caddyfile`. The example keeps the connection on your computer and forwards requests to the local FDC API.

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

In a separate terminal, run `caddy run --config ./Caddyfile` to serve the API at `https://localhost:8443`. If your computer doesn’t trust Caddy’s certificate, follow the [Caddy local HTTPS instructions](https://caddyserver.com/docs/automatic-https#local-https).

In your client terminal, save the HTTPS address and token in the `local` context. The example token is for the local development setup. For an authenticated server, use the token it issued. Save just the base address, without an API path such as `/v1`. [See integration setup](/fdc-cli/integrations/#connect-the-active-context).

```sh
(
  umask 077
  context_dir="$HOME/.fdc/contexts/local"
  printf '%s\n' 'https://localhost:8443' > "$context_dir/api-origin"
  printf '%s\n' 'local-development' > "$context_dir/api-token"
  chmod 600 "$context_dir/api-token"
)
```

Check which clients FDC sees on your PATH.

```sh
fdc integrations detect
```

Run `fdc run codex` or `fdc run claude-code` to open the client with FDC’s connection settings for that session. To start with `my-model` already selected, choose one of these commands. The part after `--` runs the client and sets its model.

```sh
fdc run codex -- codex --model my-model
# Or use Claude Code.
fdc run claude-code -- claude --model my-model
```

Send a prompt to try the model. After you exit the client, you can also check that the API streams a tool call. Use the public model name from your deployment and the integration that matches your client. For Claude Code, replace `codex` with `claude-code`.

```sh
fdc doctor --live --integration codex --model my-model
```

Look for `Streaming tool call received`. If the API doesn’t respond or the model isn’t ready, use the [diagnostics guide](/fdc-cli/workloads-and-security/diagnostics-and-observability/).
