---
title: macOS launchd
description: Run the FDC engine under a user LaunchAgent on macOS.
---

Use a LaunchAgent to start FDC automatically when you log in to your Mac. It runs with your account and keeps its output in files you can open locally.

## 1. Install the LaunchAgent

Download and extract the engine package for your Mac, either Apple Silicon or Intel. From the extracted directory, run the installer with a destination you own.

```sh
sh ./scripts/install-macos.sh "$HOME/.local/fdc" host
```

The installer writes and checks `~/Library/LaunchAgents/io.fdc.host.plist`. Look for `OK` from the plist check and the printed install path.

## 2. Configure your host

Open `$HOME/.local/fdc/config/host.toml` to see which roles the host starts. Edit the matching role files, start etcd at the configured address, and make the deployment’s model files available. See [where to put each setting](/fdc-cli/reference/configuration/#roles-and-artifact-roots).

## 3. Load and check the agent

Load the agent into your current graphical login and check what launchd sees.

```sh
domain="gui/$(id -u)"
launchctl bootstrap "$domain" "$HOME/Library/LaunchAgents/io.fdc.host.plist"
launchctl print "$domain/io.fdc.host"
```

Look for a running process in the output of `launchctl print`. The agent runs `fdcctl --config <install-dir>/config/host.toml host run`. Under the install directory, `state/host.out.log` contains standard output and `state/host.err.log` contains errors.

For a Metal worker, run `fdc host status` from a context connected to that host to see what the worker discovered. See [hosts and hardware](/fdc-cli/networking-and-scale/hosts-and-hardware/).

## Choose a role or stop the agent

To run just one role, use the installer mode `control` for `io.fdc.control.plist` or `worker` for `io.fdc.worker.plist`. Use `none` to install the files without a LaunchAgent.

When you need to unload the host, [drain any serving worker](/fdc-cli/networking-and-scale/hosts-and-hardware/) first. This removes the agent from the current login. The installed plist lets launchd load it again at the next login.

```sh
launchctl bootout "$domain" "$HOME/Library/LaunchAgents/io.fdc.host.plist"
```
