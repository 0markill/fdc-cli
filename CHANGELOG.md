# Changelog

See what changed in each FDC release so you can decide when to upgrade and what to try. FDC follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.4.3] - 2027-01-02

### Added

- One MCP server for every client. `fdc mcp stdio` and `fdc mcp serve` list models and routes and check whether a model fits. With `--allow-operator-tools`, they also cover cluster status, tuning advice, and background jobs.
- A read-only status App for MCP clients that support MCP Apps (`ui://fdc/status`), with four views: Overview, Deployments, Workers, and Diagnostics.
- `fdc status --watch` refreshes the cluster summary until you stop it. `--interval` sets the seconds between refreshes, and `--json` prints one object per snapshot.
- Four disk-streaming enhancements for models larger than memory: `parallel_verified_streaming`, `batched_direct_storage_io`, `verified_sweep_scheduling`, and `selective_streaming_layouts`. Workers permit all four by default, and each streaming stage uses only the ones that measure faster on its own file. Streaming itself stays opt-in.
- `fdc advise` suggests settings based on your workers, traffic, and current config, and can apply live policy changes after a dry run.
- `performance_enhancements_add` and `performance_enhancements_remove` change single features without rewriting the default list.
- Hosts created with `fdc create --model` share work with machines that join later, with no policy edits.
- Opt-in `bounded_trials` mode for autonomous optimization. It compares a candidate setting with the current one and stops at the exploration loss you set.
- Text to speech through `POST /v1/audio/speech`, `/audio/speech`, and `/tts`, with WAV or PCM output and optional streaming. The language model and the vocoder can run on different workers.
- Native plugin bundles for Claude Code, Codex, DeepSeek Harness, OpenCode, and Antigravity. Build them from an engine checkout. The release archives don't include them.

### Changed

- Linux `cuda12` bundles now compress their GPU kernels with LZ4 (`speed` mode) and need NVIDIA driver `550.54.14` or later (CUDA 12.4). FDC records this minimum in the bundle but doesn't check your driver against it.
- `fdc run mcp-stdio` is read-only. To keep `submit_job`, change the client's arguments to `["mcp", "stdio", "--allow-operator-tools"]`.
- Saved Codex settings go in `fdc.config.toml` instead of `config.toml`. Run `fdc integrations rollback codex` after you update, then save the profile again.
- The wire protocol changed. v0.4.3 and v0.4.2 hosts don't connect to each other, so update control and workers together. v0.4.3 also can't read worker group records saved by an older version, so undeploy your models before you update and deploy them again afterwards.

### Fixed

- MCP tool, resource, and prompt lists now include the cache fields that MCP `2026-07-28` requires. DeepSeek Harness rejected the tool list without them.

### Notes

- Runtime tests of the `cuda12` and `vulkan` bundles on physical GPUs are still open.
- No end-to-end speedup has been measured yet for the disk-streaming enhancements.

## [0.4.2] - 2027-01-02

### Added

- All 5 release targets in one signed release: Apple Silicon Mac, Intel Mac, Linux ARM64 (`aarch64-unknown-linux-gnu`), Linux x86-64, and Windows x86-64 (33 archives, 40 total assets, every archive under 2 GiB with no split parts).
- Detached GPU and accelerator backend bundles: macOS ARM64 (`metal`, `blas`), Windows x86-64 (`vulkan`, `cuda12`), Linux ARM64 (`vulkan`, `cuda12`), and Linux x86-64 (`vulkan`, `cuda12`). All three `cuda12` bundles include 174 `ggml-cuda` kernels compiled for `sm_61` to `sm_120a`, with CUDA 12.8.1 runtime libraries and NVIDIA notices.
- System One decision models (`POST /v1/systemone`) and hosted `fdc://` decision-model routing in `fdc-gateway`, with stricter private-request routing that skips non-local decision providers.
- Opt-in performance features `kv_creation_tier_placement`, `bounded_draft_kv`, and `branched_eagle3`.
- Gateway routing across clusters via `fdc run --gateway` and `fdc gateway delegate`.

### Fixed

- Cross-platform `fdc-llama-sys` build and link fixes: replaced `__uint128_t` division for MSVC, added `Send` for Windows `PipeStream`, and ordered `-lggml-base` / `-lm` properly for Linux `fdc-template-helper`.
- Packaging verification no longer rejects vendored third-party runtime libraries (such as NVIDIA `libcublas.so.12.8.4.1`) that omit `.note.gnu.build-id`, while keeping strict build-id enforcement on all FDC-built binaries and libraries.

### Notes

- Physical GPU runtime qualification (`cuda12` on Windows/Linux and `vulkan`) remains decoupled from the build pipeline and pending physical GPU test hosts.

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

[0.4.3]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.3
[0.4.2]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.2
[0.4.1]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.1
[0.4.0]: https://github.com/0markill/fdc-cli/releases/tag/v0.4.0
