---
title: Downloads
description: Choose an archive, verify its integrity and update a CLI or optional components.
---

Download FDC for your computer, or use the updater if you already have the CLI. For a local model, you’ll also want the host package, which includes the programs that load and run it.

The latest release is **v0.4.3**. It adds an MCP server with a status App, faster disk streaming, `fdc advise`, and text to speech. You can get it for all five targets, with separate `metal`, `blas`, `vulkan`, and `cuda12` backend bundles. [See what’s new](/fdc-cli/releases/whats-new/)

## Choose an archive

Find the published archives and checksums on [GitHub Releases](https://github.com/0markill/fdc-cli/releases). Match your operating system and processor to the filename.

| OS | Architecture | Release target | Core archive |
| --- | --- | --- | --- |
| macOS | Apple Silicon | `aarch64-apple-darwin` | `fdc-aarch64-apple-darwin.tar.gz` |
| macOS | Intel | `x86_64-apple-darwin` | `fdc-x86_64-apple-darwin.tar.gz` |
| Linux | ARM64, glibc | `aarch64-unknown-linux-gnu` | `fdc-aarch64-unknown-linux-gnu.tar.gz` |
| Linux | x86-64, glibc | `x86_64-unknown-linux-gnu` | `fdc-x86_64-unknown-linux-gnu.tar.gz` |
| Windows | x86-64, MSVC | `x86_64-pc-windows-msvc` | `fdc-x86_64-pc-windows-msvc.zip` |

The core download includes `fdc` and its `plugins/` directory. Keep them together when you unpack the archive. You can use the CLI to connect to an existing host without Python or a local inference engine.

To run models on this machine, add the host package. It includes `fdcctl`, the control service, the worker, and `etcd v3.7.1`. For GPU acceleration, add the [backend bundles](#backend-bundles) that match your hardware. You can also download `fdc-gateway` and `fdc-relay` as standalone services, or `fdc-adapter-tools` for Python tools that work with model adapters.

### Backend bundles

Backend bundles are separate from the host package. When you install `host`, the default `--backends auto` selects every bundle that matches your machine and attaches them side by side. [Choose backends yourself](/fdc-cli/getting-started/installation/#gpu-drivers-and-backend-bundles) if you’d rather not use the default.

| Release target | Bundles in v0.4.3 |
| --- | --- |
| `aarch64-apple-darwin` | `metal`, `blas` |
| `x86_64-apple-darwin` | None. The host package runs models on the CPU. |
| `aarch64-unknown-linux-gnu` | `vulkan`, `cuda12` |
| `x86_64-unknown-linux-gnu` | `vulkan`, `cuda12` |
| `x86_64-pc-windows-msvc` | `vulkan`, `cuda12` |

FDC doesn’t install GPU drivers. The NVIDIA driver, Vulkan loader and driver (ICD), ROCm/HIP driver, and Intel Level Zero driver are host prerequisites, so install the ones your GPUs need first.

**Linux `cuda12` needs NVIDIA driver `550.54.14` or later** (CUDA 12.4), because its GPU kernels are compressed to fit. FDC doesn’t check this for you, so run `nvidia-smi` to see your version before you install. [See which GPUs need a newer driver](/fdc-cli/getting-started/installation/#gpu-drivers-and-backend-bundles).

Runtime tests of the v0.4.3 `cuda12` and `vulkan` bundles on physical GPUs are still open.

**Not in v0.4.3:** `hip` (ROCm) and `sycl` (Intel oneAPI) for Linux x86-64. The release tooling can package both, with multipart archives for large vendor runtimes. Before either is published, it still needs builds against the external Linux SDKs and qualification on physical GPUs.

## Verify before installing

1. **Check the download.** Get `SHA256SUMS` from the same release as the archive. Use `shasum -a 256` on macOS, `sha256sum` on Linux, or `Get-FileHash -Algorithm SHA256` on Windows, followed by the archive filename. The result should match the line for that exact file. Keep `plugins/SHA256SUMS` with the plugins if your bundle includes it.
2. **Check who published it.** The signed `release-<target>.json` or `release.json` lists the archives. The updater uses a trusted Ed25519 public key to verify the signature. It also checks the target, manifest validity, and whether the release would roll back the installed version. Before installing, it checks each selected archive against the signed manifest.
3. **Use your publisher’s key for private releases.** Get the public key through a separate trusted channel. Supply the file with `--publisher-key`. It can contain 32 raw bytes or 64 hexadecimal characters. Without that flag, the updater looks for `~/.fdc/publisher.ed25519` and then uses the built-in official key.

## Update

If you run your own hosts on an older version, [read what changes for your cluster](/fdc-cli/releases/whats-new/) before you move them to v0.4.3. Update all of them together.

To see what’s available, check the signed release. FDC prints your current version and the one it found.

```sh
fdc update --check
```

To preview an exact version with optional components, name the release and components in a dry run. FDC prints where it would install the files and which components it would use. Both the check and the dry run verify the manifest without downloading the archives.

```sh
fdc update --dry-run --version v0.4.3 --components gateway,relay
```

To update from the latest signed release and include the gateway and relay, run the update without the dry-run option.

```sh
fdc update --components gateway,relay
```

For a Windows ZIP, use the PowerShell installer or Scoop to replace the CLI. For Homebrew or Scoop, upgrade with the package manager you used to install FDC. [See updater options](/fdc-cli/reference/cli/#fdc-update) or [set up your own mirror](/fdc-cli/deployment/hosting-these-docs/#release-mirror).
