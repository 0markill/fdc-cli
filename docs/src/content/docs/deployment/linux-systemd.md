---
title: Linux systemd
description: Install the engine payload and manage host, worker or control units on Linux.
---

Use the Linux engine package for systemd. The lean [CLI installer](/fdc-cli/getting-started/installation/) installs binaries and selected components. The engine package includes service templates and an installer that renders the install path into them.

From the extracted engine package, install the managed host unit into a root-owned destination. Ensure that etcd, model artifacts and role configuration are available before starting it.

```sh
sudo sh ./scripts/install-linux.sh /opt/fdc host
sudo systemctl daemon-reload
sudo systemctl enable --now fdc-host.service
sudo systemctl status fdc-host.service
sudo journalctl -u fdc-host.service -f
```

| Installer mode | Unit | Config |
| --- | --- | --- |
| `host` | `fdc-host.service` | `config/host.toml` |
| `control` | `fdc-control.service` | `config/control.toml` |
| `worker` | `fdc-worker.service` | `config/worker.toml` |
| `none` | No unit installed | Run roles manually |

The unit runs as the `fdc` service user. Use either the managed host unit or separate role units for a given role and listener. The installer makes the state and model directories usable by the service account. The control and worker units start their corresponding binaries with the role config file as a positional argument.

On a serving host, drain the worker with [host operations](/fdc-cli/networking-and-scale/hosts-and-hardware/) before stopping its unit. After a config change, restart the applicable service and verify `fdc status`. See [configuration](/fdc-cli/reference/configuration/) for the boundaries between supervisor and worker budgets.
