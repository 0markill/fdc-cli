# FDC

**Run AI models on hardware you already have.** Start on one computer, add workers on your network, or connect clusters across the internet. FDC can run on a CPU. GPU memory (VRAM) can speed things up.

[![Release v0.4.2](https://img.shields.io/badge/release-v0.4.2-blue)](https://github.com/0markill/fdc-cli/releases/tag/v0.4.2)
[![Docs](https://img.shields.io/badge/docs-read-green)](https://0markill.github.io/fdc-cli/)
[![License Apache-2.0 / MIT](https://img.shields.io/badge/license-Apache--2.0%20%2F%20MIT-green)](#license)

## Install

Choose your platform to install the CLI and its integration plugins. The installer prints where it put them.

**macOS and Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/0markill/fdc-cli/main/install.ps1 | iex
```

To check for a newer release, run `fdc update --check`. To install an update, run `fdc update`. If you installed from a Windows ZIP or used Homebrew or Scoop, update through your original installer or package manager. Find archives and checksums on [GitHub Releases](https://github.com/0markill/fdc-cli/releases).

## Quickstart

Run your first model on one computer and use it from Codex CLI or Claude Code. The [quickstart](https://0markill.github.io/fdc-cli/getting-started/quickstart/) walks you through installing the host package, loading a model, and connecting your coding tool.

Once you’ve set up the local connection, `fdc run codex` starts Codex with those settings. To add a model after startup, run `fdc deploy --manifest ./model.toml --model ./model.gguf` with the manifest and model from the guide.

If the control and worker executables are next to your `fdc` binary, you can start them with `fdc create --config ./config/host.toml`.

## Run models larger than memory

If a model doesn’t fit in RAM or VRAM, add a machine, or turn on SSD streaming. A worker then reads the weights from disk as it runs. This works for Llama, Qwen3.5, and mixture-of-experts models. FDC checks every block against its SHA-256 digest before using it.

Four enhancements that landed in the engine after v0.4.2 can overlap that check with reading and compute, batch reads through the operating system, and reuse blocks already in memory. They’re permitted by default, and each streaming stage uses only the ones that measure faster on its own file. Models that fit in memory pay nothing for them, and streaming itself stays opt-in. [See how disk-streaming acceleration works](https://0markill.github.io/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration).

## Supported integrations

Install your client separately. FDC gives it connection settings for the session. Integrations that support saving settings let you opt in.

| Integration | Protocol | Config mode |
| --- | --- | --- |
| [Codex CLI](https://0markill.github.io/fdc-cli/integrations/codex/) | `openai_responses` | `codex_profile` |
| [Claude Code](https://0markill.github.io/fdc-cli/integrations/claude-code/) | `anthropic_messages` | `claude_settings` |
| [OpenCode](https://0markill.github.io/fdc-cli/integrations/opencode/) | `openai_chat` | `opencode_provider` |
| [DeepSeek TUI](https://0markill.github.io/fdc-cli/integrations/deepseek-cli/) | `openai_chat` | `session_only` with the `openai` provider |
| [Antigravity](https://0markill.github.io/fdc-cli/integrations/antigravity/) | `mcp_stdio` | `mcp_server` |
| [MCP stdio](https://0markill.github.io/fdc-cli/integrations/mcp-stdio/) | `mcp_stdio` | `session_only` |
| [OpenAI SDK](https://0markill.github.io/fdc-cli/integrations/openai-sdk/) | `openai_responses` | `session_only` |
| [Anthropic SDK](https://0markill.github.io/fdc-cli/integrations/anthropic-sdk/) | `anthropic_messages` | `session_only` |

## Documentation

- [Overview](https://0markill.github.io/fdc-cli/getting-started/overview/), [installation](https://0markill.github.io/fdc-cli/getting-started/installation/), [concepts](https://0markill.github.io/fdc-cli/getting-started/concepts/), and the [interactive simulator](https://0markill.github.io/fdc-cli/interactive-simulator/)
- [Integrations](https://0markill.github.io/fdc-cli/integrations/) and [connecting more devices](https://0markill.github.io/fdc-cli/networking-and-scale/networks-and-join-keys/)
- [Finding models](https://0markill.github.io/fdc-cli/models/discovery-and-catalogs/) and [using adapters](https://0markill.github.io/fdc-cli/adapters-and-routing/adapter-lifecycle/)
- [Background jobs](https://0markill.github.io/fdc-cli/workloads-and-security/deadline-jobs/) and [security](https://0markill.github.io/fdc-cli/workloads-and-security/security-and-auth/)
- [Kubernetes](https://0markill.github.io/fdc-cli/deployment/kubernetes/) and [hosting the docs and release files](https://0markill.github.io/fdc-cli/deployment/hosting-these-docs/)
- [CLI reference](https://0markill.github.io/fdc-cli/reference/cli/), [release notes](https://0markill.github.io/fdc-cli/releases/whats-new/), and [downloads](https://0markill.github.io/fdc-cli/releases/downloads/)

## Self-hosting and release mirrors

From the repository root, build and run the docs container. Open `http://localhost:8080/fdc-cli/` to see the site. The optional read-only mount lets you serve release files under `/releases/`.

```sh
docker build -f deploy/docs-container/Dockerfile -t fdc-docs .
docker run --rm -p 8080:80 -v "$PWD/mirror:/srv/releases:ro" fdc-docs
```

In your mirror, put the archives and `SHA256SUMS` in `download/v0.4.2/`. Put the current set in `latest/download/`. To install from the mirror, set `FDC_MIRROR` to a URL such as `https://your-mirror.example/releases`.

The core download is `fdc-<target>.tar.gz` on macOS and Linux, or `fdc-<target>.zip` on Windows. Keep `plugins/` beside the CLI. Optional archives use `fdc-<component>-<target>` with the same extension. The installers check each archive against `SHA256SUMS` and place optional components under `components/<component>/`. They also put the selected gateway and relay executables beside the CLI.

If you publish releases, copy the final archives and `SHA256SUMS` from `dist-release` into your release assets directory. Run `python3 scripts/dist_sync.py <assets-dir> --version 0.4.2` to update the release index, Homebrew formula, and Scoop manifest. Publish the signed updater manifests with the archives.

You can also run your own gateway or relay with the [Kubernetes manifests](deploy/k8s/), or launch the loopback **3D Cluster Walk & Full Observability Showcase** (Apache SkyWalking 11 Horizon 3D + Grafana 34-metric Control Panel + Tempo + Loki) with Tilt:

```sh
tilt up -- --mode=demo   # turnkey multi-node showcase walkthrough
tilt up                  # attach to your own local FDC cluster on 127.0.0.1:4317
```

See [Diagnostics and observability](https://0markill.github.io/fdc-cli/workloads-and-security/diagnostics-and-observability/#watch-a-cluster-in-local-dashboards) for stack flags (`--stack=skywalking`, `--stack=grafana`, `--node-cubes=false`) and credential paths.

## License

Choose either the [Apache 2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT) license.
