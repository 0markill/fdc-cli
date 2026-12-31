# FDC

**Pool heterogeneous compute for inference. VRAM is a buff, not a requirement. From one machine to internet scale.**

[![Release v0.4.0](https://img.shields.io/badge/release-v0.4.0-blue)](https://github.com/0markill/fdc-cli/releases/tag/v0.4.0)
[![Docs](https://img.shields.io/badge/docs-read-green)](https://0markill.github.io/fdc-cli/)
[![License Apache-2.0 / MIT](https://img.shields.io/badge/license-Apache--2.0%20%2F%20MIT-green)](#license)

## Install

**macOS and Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/0markill/fdc-cli/main/install.ps1 | iex
```

Run `fdc update` to update the CLI or `fdc update --check` to check for a newer release. Windows ZIP, Homebrew, and Scoop users can upgrade through their original installer. Find platform archives and checksums on [GitHub Releases](https://github.com/0markill/fdc-cli/releases).

## Quickstart

Set up a host bundle, etcd, an active FDC context, and Codex CLI as shown in the [quickstart](https://0markill.github.io/fdc-cli/getting-started/quickstart/). Use the managed host configuration and model deployment manifest from that guide. Leave the host running in its own terminal.

```sh
fdc create --config ./config/host.toml
fdc deploy --manifest ./model.toml --model ./model.gguf
fdc run codex
```

## Supported integrations

Client sessions use `session_only` configuration by default. The configured mode below is the manifest's transform when you opt in to persistent configuration.

| Integration | Protocol | Configured mode |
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

- [Getting started](https://0markill.github.io/fdc-cli/getting-started/overview/), [install](https://0markill.github.io/fdc-cli/getting-started/installation/), [quickstart](https://0markill.github.io/fdc-cli/getting-started/quickstart/), [concepts](https://0markill.github.io/fdc-cli/getting-started/concepts/), and the [interactive simulator](https://0markill.github.io/fdc-cli/interactive-simulator/)
- [Integrations](https://0markill.github.io/fdc-cli/integrations/) and [networking and scale](https://0markill.github.io/fdc-cli/networking-and-scale/networks-and-join-keys/)
- [Models](https://0markill.github.io/fdc-cli/models/discovery-and-catalogs/) and [adapters and routing](https://0markill.github.io/fdc-cli/adapters-and-routing/adapter-lifecycle/)
- [Workloads](https://0markill.github.io/fdc-cli/workloads-and-security/deadline-jobs/) and [security](https://0markill.github.io/fdc-cli/workloads-and-security/security-and-auth/)
- [Deployment](https://0markill.github.io/fdc-cli/deployment/kubernetes/) and [self-hosting and release mirrors](https://0markill.github.io/fdc-cli/deployment/hosting-these-docs/)
- [CLI reference](https://0markill.github.io/fdc-cli/reference/cli/), [release notes](https://0markill.github.io/fdc-cli/releases/whats-new/), and [downloads](https://0markill.github.io/fdc-cli/releases/downloads/)

## Self-hosting and release mirrors

Build the docs container from the repository root. The optional read-only mirror volume serves release assets under `/releases/`. The site is at `http://localhost:8080/fdc-cli/`.

```sh
docker build -f deploy/docs-container/Dockerfile -t fdc-docs .
docker run --rm -p 8080:80 -v "$PWD/mirror:/srv/releases:ro" fdc-docs
```

Under the mirror root, place the release's archives and `SHA256SUMS` in `download/v0.4.0/` and publish the current set at `latest/download/`. Point the installer at `https://your-mirror.example/releases` with `FDC_MIRROR`.

The core archive is `fdc-<target>.tar.gz` on macOS and Linux or `fdc-<target>.zip` on Windows. It contains the CLI and `plugins/` at the archive root. Optional component archives use `fdc-<component>-<target>` with the same extension and install under `components/<component>/` inside the install directory. The installers also place the selected gateway and relay executables beside the CLI so it can launch them. Both installers check each fetched archive against its entry in `SHA256SUMS`.

For release maintainers, stage the public archive names and their `SHA256SUMS` from the finalized `dist-release` outputs, then run `python3 scripts/dist_sync.py <assets-dir> --version 0.4.0` to stamp the release index, Homebrew formula, and Scoop manifest. Publish the signed updater manifests alongside the release assets.

See the [Kubernetes manifests](deploy/k8s/) for self-hosted gateway and relay deployments.

## License

Licensed under either [Apache 2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT), at your option.
