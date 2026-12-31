---
title: macOS launchd
description: Run the FDC engine under a user LaunchAgent on macOS.
---

Choose the package matching your Mac’s architecture. The engine package’s macOS installer writes a LaunchAgent under the current user’s `~/Library/LaunchAgents/` and validates the generated plist. Use a destination you own for a user agent. Configure etcd and the engine role documents before starting it.

```sh
sh ./scripts/install-macos.sh "$HOME/.local/fdc" host
domain="gui/$(id -u)"
launchctl bootstrap "$domain" "$HOME/Library/LaunchAgents/io.fdc.host.plist"
launchctl print "$domain/io.fdc.host"
```

The `host` mode installs `io.fdc.host.plist`. Its program arguments invoke `fdcctl --config <install-dir>/config/host.toml host run`. The plist writes the host’s stdout and stderr to `state/host.out.log` and `state/host.err.log` inside the install directory. Modes `control` and `worker` install the corresponding `io.fdc.control.plist` and `io.fdc.worker.plist`. Mode `none` installs without an agent.

Drain a serving worker before taking the agent down.

```sh
launchctl bootout "$domain" "$HOME/Library/LaunchAgents/io.fdc.host.plist"
```

For Metal workers, use [host status](/fdc-cli/networking-and-scale/hosts-and-hardware/) to inspect discovered capacity on the same user and host where the worker runs.
