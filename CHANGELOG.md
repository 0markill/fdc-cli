# Changelog

All notable changes to FDC's public distribution are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.0] - 2027-01-01

### Added

- Initial public CLI distribution for Apple Silicon and Intel macOS, x86-64 Linux, and x86-64 Windows. The lean core includes the CLI and bundled integration manifests.
- Shell and PowerShell installers with SHA-256 verification, version pinning, mirror selection, optional components, and dry runs. Added a release index and Homebrew and Scoop package templates.
- Network creation, enrollment, configuration reconciliation, diagnostics, contexts, join keys, device inspection, and host resource controls for heterogeneous inference pools.
- Model discovery and inspection, external catalog feeds, immutable deployments, deployment draining, adapter management, and offline adapter tooling.
- Gateway, provider, and route management, scoped access tokens, and connection profiles. Added optional gateway, relay, host, and adapter-tools distribution lanes and Kubernetes examples for self-hosted gateways and relays.
- Client detection, integration configuration and rollback, and session-scoped launch for Codex CLI, Claude Code, OpenCode, DeepSeek TUI, Antigravity, MCP stdio, OpenAI SDK, and Anthropic SDK. Added the official marketplace catalog.
- Deadline jobs and saved inference sessions, plus the `fdc update` release interface.
- Starlight documentation, GitHub Pages publishing, a self-hosted docs container with an optional static release mirror, distribution verification CI, and issue forms.

[0.4.0]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.0
