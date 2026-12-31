---
title: Windows
description: Run foreground roles, a per-user startup or the engine’s Windows service.
---

Run FDC in PowerShell to try it out, or install it as a service to start with Windows. Use the x86-64 MSVC engine ZIP for either setup. The [CLI installation guide](/fdc-cli/getting-started/installation/) covers Scoop and the lean CLI.

## Start in the foreground

1. Extract the engine ZIP and open PowerShell in the extracted directory. Install to your user profile with automatic startup disabled.

   ```powershell
   .\scripts\install-windows.ps1 -StartupMode None
   ```

   The installer prints the destination. The default is `%LOCALAPPDATA%\FDC`.

2. Open `config\host.toml` there to see which roles will start. Edit the corresponding files under `config\`, start etcd, and put the model files where the worker can read them. See [configuration](/fdc-cli/reference/configuration/#roles-and-artifact-roots).

3. Start the host and leave the PowerShell window open while you use it.

   ```powershell
   .\scripts\run-windows.ps1 -InstallDir "$env:LOCALAPPDATA\FDC" -Role Host
   ```

   The runner reads the installed files from `-InstallDir`. To start a single role, use `-Role Control` or `-Role Worker` with that role’s config in place.

If you want the host to start when you sign in, install with `-StartupMode UserRun`. It adds a startup entry named `FDCHost` for your account.

## Run under the Service Control Manager

1. Open PowerShell as Administrator in the extracted engine directory. Install the host service in a dedicated, secured directory under Program Files or ProgramData. The default is `%ProgramFiles%\FDC`.

   ```powershell
   .\scripts\install-windows.ps1 -StartupMode Service -ServiceName fdc-host
   Get-Service -Name fdc-host
   ```

   `Get-Service` shows the registered service. A fresh install registers it for automatic startup and leaves it stopped.

2. Set up the installed host config, its role files, and the services they connect to. Then start the service and confirm PowerShell shows `Running`.

   ```powershell
   Start-Service -Name fdc-host
   Get-Service -Name fdc-host
   ```

The service runs `fdcctl.exe --config <install-dir>\config\host.toml host service --name fdc-host`. Before stopping it, [drain any worker that’s serving requests](/fdc-cli/networking-and-scale/hosts-and-hardware/).

For a ZIP-based CLI update, use the PowerShell installer or Scoop to extract and install the new executable.
