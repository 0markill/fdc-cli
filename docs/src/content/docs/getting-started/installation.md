---
title: Installation
description: Install the lean FDC CLI, add a local host, and use release mirrors or signed updates.
---

## Add a local host

The installers default to the lean CLI. Select `host` when you need the control plane and worker on this machine. Review the installer’s target and install directory with its dry-run option before choosing a service manager.

Client integrations discover separately installed applications and SDKs. After installing FDC, run `fdc --version` and `fdc integrations list` to check the CLI and shipped plugin manifests. Use [deployment guides](/fdc-cli/deployment/linux-systemd/) for supervised services.

## Air-gapped and self-hosted installs

Publish release files under your [mirror root](/fdc-cli/deployment/hosting-these-docs/#release-mirror). Set `FDC_MIRROR` for the bootstrap installers and transfer the installer itself onto the target when public network access is unavailable.

```sh
FDC_MIRROR=https://mirror.example.org/releases sh ./install.sh --version v0.4.0 --components host
```

```powershell
$env:FDC_MIRROR = 'https://mirror.example.org/releases'
.\install.ps1 -Version v0.4.0 -Components host
```

For a machine without any network path, use the matching verified archives and preserve the executable-relative plugin and library layout when unpacking. A machine with FDC already installed can inspect a local signed bundle.

```sh
fdc update --dry-run --bundle-dir ./fdc-release --publisher-key ./publisher.ed25519
```

The updater uses `FDC_RELEASE_URL` or `--release-url` for an HTTP-accessible signed release directory. With a local bundle, supply its matching signed manifest and archives. The [downloads guide](/fdc-cli/releases/downloads/#verify-before-installing) explains the integrity checks.

## Update an existing CLI

```sh
fdc update --check
fdc update --dry-run
fdc update
```

Use `brew upgrade fdc` or `scoop update fdc` for package-managed installs. See [update flags](/fdc-cli/reference/cli/#fdc-update).
