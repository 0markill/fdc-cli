# Changelog

See what changed in each FDC release so you can decide when to upgrade and what to try. FDC follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.1] - 2027-01-01

### Added

- Full CLI onboarding and local host workflow: `fdc invite create|list|inspect|revoke`, SPKI-pinned `fdc join`, `fdc devices approve|revoke`, `fdc token create|list|revoke`, zero-config local `fdc create`, and `fdc host stop|limits`.
- Durable Mixture-of-LoRAs gateway administration (`fdc route`, `fdc provider`), owner-only `fdc relay status`, and atomic `fdc session fork`.
- Revision-checked `fdc adapter sync --prune` with an inventory fence across adapter mutations.
- End-to-end `fdc adapter warm [--to-disk]` with owner-routed forwarding, funded elastic residency hints, and verified disk-only worker caching.
- Atomic `fdc adapter activate --as <alias>` with shared public-model name claims, lifecycle invalidation on replacement/drain/deactivation, binding-aware HTTP model resolution, and typed discovery.

### Changed

- Updated wire protocol (`v33`), worker session protocol (`fdc.v1.7`), control presence (`32`), state layout (`9`), and adapter-set head format (`3`). Upgrading a `v0.4.0` cluster requires a fresh store and matching `v0.4.1` hosts.
- Rebuilt documentation landing page (continuous scroll request story without external CDN), real-time layer simulator, spot/elastic scaling guide, and outcome-focused CLI/config prose.

## [0.4.0] - 2027-01-01

### Added

- The first public FDC CLI, with packages for Apple Silicon and Intel Macs, x86-64 Linux, and x86-64 Windows. The core download includes the CLI and its integration plugins.
- Shell and PowerShell installers that check downloads against SHA-256 checksums. Choose a version, a mirror, or extra components, and preview the install before it runs. Added a release index and package templates for Homebrew and Scoop.
- Tools to set up a cluster, save connections, check devices, and diagnose problems. FDC also defines join keys and controls for which resources a host can share.
- Model discovery, inspection, and external catalogs. Deploy an exact version of a model, let active requests finish before removing it, and manage adapters that specialize it.
- An optional local host package, standalone gateway and relay, and offline Python tools for converting, resizing, merging, and transferring adapters. Added Kubernetes examples for hosting a gateway or relay yourself.
- Integrations for Codex CLI, Claude Code, OpenCode, DeepSeek TUI, Antigravity, MCP stdio, the OpenAI SDK, and the Anthropic SDK. Launch a client with settings for that session, or opt in to saving settings where supported. Added a marketplace catalog and a way to undo supported config changes.
- Background jobs with deadlines, saved inference sessions, and signed updates through `fdc update`.
- A documentation site on GitHub Pages. You can also host the docs and a release mirror in a container. Added automated checks for release packaging and forms for reporting issues.

[0.4.1]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.1
[0.4.0]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.0
