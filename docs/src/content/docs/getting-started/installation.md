---
title: Installation
description: Install the lean FDC CLI, add a local host, and use release mirrors or signed updates.
hero:
  tagline: Install the FDC CLI to connect to an existing cluster. Add the host package if you want to run a model on this computer.
---

To check your install, run the commands below. You should see the CLI version and a list of the integration plugins that came with it. Install the coding tool or SDK you want to use separately.

```sh
fdc --version
fdc integrations list
```

## Add a local host

The default install gives you the CLI and its plugins. To run a model locally, add the host component. It includes a control service to take requests and a worker to run the model.

On macOS or Linux, ask for the host package when you run the installer. It prints the install directory when it finishes. To preview that directory and the downloads first, add `--dry-run` to the end of the command.

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host
```

On Windows, save [install.ps1](https://raw.githubusercontent.com/0markill/fdc-cli/main/install.ps1) and run it from the same directory. To preview the install first, add `-DryRun`.

```powershell
.\install.ps1 -Components host
```

Next, [run a model on your computer](/fdc-cli/getting-started/quickstart/). If you want FDC to start as a background service on Linux, see [running FDC with systemd](/fdc-cli/deployment/linux-systemd/).

### GPU drivers and backend bundles

FDC doesn’t install kernel or display drivers. Install your GPU vendor’s driver before you add the host:

- **NVIDIA:** the CUDA driver. On Linux, `cuda12` needs version `550.54.14` or later. Run `nvidia-smi` to see yours, because FDC doesn’t check it for you. GPUs with CUDA compute capability 6.1 to 9.0, except 8.6 and 8.9, need a driver that supports CUDA 12.8, because the driver compiles their kernels when a model loads.
- **AMD:** the ROCm/HIP driver, or a Vulkan driver (ICD).
- **Intel:** the Level Zero driver, or a Vulkan driver.
- **Apple:** nothing to install. Metal is built into macOS.

FDC’s own GPU support comes in signed `ggml` backend bundles. When you install `host`, both installers default to `--backends auto` (`-Backends auto` in PowerShell, or `FDC_BACKENDS=auto` for either one). FDC then checks your machine for:

- its GPUs
- the driver libraries installed in the OS
- each GPU’s architecture: the CUDA compute capability for NVIDIA, the `gfx*` target reported by KFD for AMD, and the PCI ID or portable `spir64` target for Intel

It downloads every compatible bundle in the release and attaches them side by side. A machine with an NVIDIA GPU can get `cuda12` alongside `vulkan`. A Linux host with NVIDIA, AMD, and Intel GPUs can get `cuda12`, `hip`, and `sycl` when the release includes those bundles. v0.4.3 doesn’t include `hip` or `sycl`. [See the bundles for each target](/fdc-cli/releases/downloads/#backend-bundles).

To choose for yourself, pass a comma-separated list, or use `none` or `cpu` to add no GPU support. On macOS or Linux, the option is `--backends`. This example is for a Linux machine:

```sh
curl -fsSL https://raw.githubusercontent.com/0markill/fdc-cli/main/install.sh | sh -s -- --components host --backends cuda12,vulkan
```

On Windows, it’s `-Backends`:

```powershell
.\install.ps1 -Components host -Backends cuda12,vulkan
```

To change backends later, run one of these and restart the host. Your new choice replaces the backends it has now, so list every one you want to keep.

```sh
# Download from the release
fdc host install-backends --backends cuda12,vulkan

# Use a signed bundle you already have, with no network access
fdc host install-backends --backends auto --offline --bundle-dir ./fdc-release

# Use a backend you built yourself
fdc host install-backends --backends auto --offline --local-backend ./my-backend
```

FDC doesn’t check the signature of a `--local-backend`, so only use one you trust. To see the GPUs, drivers, and installed backends FDC found, run:

```sh
fdc doctor --backends
```

## Air-gapped and self-hosted installs

If your computer can reach an internal server, you can download FDC from that server. Put the release files at your [mirror root](/fdc-cli/deployment/hosting-these-docs/#release-mirror) and bring a copy of the installer to the target machine.

Point the installer to your mirror with `FDC_MIRROR`. These examples install the CLI and host package for v0.4.3. Replace the example URL with yours.

```sh
FDC_MIRROR=https://mirror.example.org/releases sh ./install.sh --version v0.4.3 --components host
```

```powershell
$env:FDC_MIRROR = 'https://mirror.example.org/releases'
.\install.ps1 -Version v0.4.3 -Components host
```

If the computer has no network access, transfer the matching verified archives. Unpack them with the plugins and libraries in the same locations relative to their executables.

If FDC is already installed, you can preview an update entirely offline. Put the signed manifest and archives in `./fdc-release` and bring a trusted copy of the publisher’s public key. This command checks the manifest and lists what FDC would install.

```sh
fdc update --dry-run --bundle-dir ./fdc-release --publisher-key ./publisher.ed25519
```

If your signed bundle is on a server, use its download directory as the value of `FDC_RELEASE_URL` or pass it with `--release-url`. See [how FDC verifies releases](/fdc-cli/releases/downloads/#verify-before-installing).

## Update an existing CLI

Check for a newer signed release, preview what it would install, or install it. Each command can run on its own.

```sh
fdc update --check
fdc update --dry-run
fdc update
```

If you installed with a package manager, use `brew upgrade fdc` or `scoop update fdc`. For a Windows ZIP install, use the PowerShell installer or Scoop. [See all updater options](/fdc-cli/reference/cli/#fdc-update).
