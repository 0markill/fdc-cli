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

## Air-gapped and self-hosted installs

If your computer can reach an internal server, you can download FDC from that server. Put the release files at your [mirror root](/fdc-cli/deployment/hosting-these-docs/#release-mirror) and bring a copy of the installer to the target machine.

Point the installer to your mirror with `FDC_MIRROR`. These examples install the CLI and host package for v0.4.2. Replace the example URL with yours.

```sh
FDC_MIRROR=https://mirror.example.org/releases sh ./install.sh --version v0.4.2 --components host
```

```powershell
$env:FDC_MIRROR = 'https://mirror.example.org/releases'
.\install.ps1 -Version v0.4.2 -Components host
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
