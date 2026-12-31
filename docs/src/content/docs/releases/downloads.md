---
title: Downloads
description: Choose an archive, verify its integrity and update a CLI or optional components.
---

Use the matching archive from [GitHub Releases](https://github.com/0markill/fdc-cli/releases).

| OS | Architecture | Release target | Core archive |
| --- | --- | --- | --- |
| macOS | Apple Silicon | `aarch64-apple-darwin` | `fdc-aarch64-apple-darwin.tar.gz` |
| macOS | Intel | `x86_64-apple-darwin` | `fdc-x86_64-apple-darwin.tar.gz` |
| Linux | x86-64, glibc | `x86_64-unknown-linux-gnu` | `fdc-x86_64-unknown-linux-gnu.tar.gz` |
| Windows | x86-64, MSVC | `x86_64-pc-windows-msvc` | `fdc-x86_64-pc-windows-msvc.zip` |

The lean core CLI ships `fdc` and the adjacent `plugins/` directory. It can connect to an existing host or cell. For local inference, add the host package with `fdcctl`, control and worker, and the appropriate `ggml-backends-*` bundle where offered. The optional `fdc-gateway` and `fdc-relay` are standalone services. The optional `fdc-adapter-tools` package is a Python toolkit. Core itself has no Python or native inference runtime dependency.

## Verify before installing

1. Download the archive and the matching release’s `SHA256SUMS`. Check the archive against its exact entry with `shasum -a 256` on macOS, `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` on Windows. Keep `plugins/SHA256SUMS` with a bundle that supplies it.
2. Authenticate the release using the pinned Ed25519 publisher key and signed `release-<target>.json` (or `release.json`). The updater verifies the signed manifest’s target, validity and recorded rollback state. During installation it also verifies each selected component’s digest before applying it.
3. When using a private publisher, distribute the trusted key separately. Supply its raw 32 bytes or 64-character hex via `--publisher-key`. FDC otherwise checks `~/.fdc/publisher.ed25519` before falling back to the built-in official key.

## Update

```sh
fdc update --check
fdc update --dry-run --version v0.4.0 --components gateway,relay
fdc update --components gateway,relay
```

Check and dry-run verify the manifest without fetching component payloads. The install path extracts tarballs and writes other selected assets as files. To replace a Windows CLI delivered as a ZIP, use the PowerShell installer or Scoop. For Homebrew and Scoop installs, upgrade with the original package manager. See [all updater flags](/fdc-cli/reference/cli/#fdc-update) and [mirror setup](/fdc-cli/deployment/hosting-these-docs/#release-mirror).
