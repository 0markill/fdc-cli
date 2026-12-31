---
title: Windows
description: Run foreground roles, a per-user startup or the engine’s Windows service.
---

Use the x86-64 MSVC package. [Installation](/fdc-cli/getting-started/installation/) covers the lean CLI and Scoop. The engine ZIP includes its own PowerShell installer and runner for supervised engine roles.

## Start in the foreground

From the extracted engine package, install in the current user’s profile. The default destination in non-service mode is `%LOCALAPPDATA%\FDC`.

```powershell
.\scripts\install-windows.ps1 -StartupMode None
.\scripts\run-windows.ps1 -InstallDir "$env:LOCALAPPDATA\FDC" -Role Host
```

The runner accepts `Host`, `Control` or `Worker`. Configure the corresponding files under `config\` before running. For start at login, `-StartupMode UserRun` installs a current-user Run entry named `FDCHost`.

## Run under the Service Control Manager

From an elevated PowerShell window, use `Service` mode. The default service destination is `%ProgramFiles%\FDC`. This mode requires a dedicated secured directory under Program Files or ProgramData.

```powershell
.\scripts\install-windows.ps1 -StartupMode Service -ServiceName fdc-host
Get-Service -Name fdc-host
Start-Service -Name fdc-host
```

Start only after configuring the host roles and backing services. The registered command invokes `fdcctl.exe --config <install-dir>\config\host.toml host service --name fdc-host`. Drain serving work before stopping the service. For a ZIP-based CLI update, use the PowerShell installer or Scoop so the replacement binary is extracted.
