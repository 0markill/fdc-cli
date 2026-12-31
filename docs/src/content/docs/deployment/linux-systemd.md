---
title: Linux systemd
description: Install the engine payload and manage host, worker or control units on Linux.
---

Run FDC under systemd if you want it to start at boot and keep its logs in the system journal. The Linux engine package includes the installer and service files you need.

## 1. Install the host service

Download and extract the Linux host package, then open a terminal in the extracted directory. Use the [CLI installer](/fdc-cli/getting-started/installation/) separately if you also need the `fdc` command.

```sh
sudo sh ./scripts/install-linux.sh /opt/fdc host
```

The installer prints `installed /etc/systemd/system/fdc-host.service`. It sets up the `fdc` service account and gives it access to the state and model directories. Use a root-owned destination such as `/opt/fdc`.

## 2. Configure your host

Open `/opt/fdc/config/host.toml` to see which roles the service will start. Edit the role files next to it. Start etcd at the address in your control config, then supply the model files and identities referenced by the deployment config. The [configuration examples](/fdc-cli/reference/configuration/#roles-and-artifact-roots) explain where these settings go.

## 3. Start FDC and check the logs

Reload systemd so it sees the installed unit, then start FDC and enable it at boot.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now fdc-host.service
sudo systemctl status fdc-host.service
```

Look for `active (running)`. To follow the logs as FDC starts its roles, run:

```sh
sudo journalctl -u fdc-host.service -f
```

If you kept the loopback development addresses, import the operator profile from the extracted package into a new context called `local`. The status command then reports your connected workers and ready deployments.

```sh
fdc --context local profile import --file ./config/fdcctl.toml
fdc --context local status
```

For an authenticated deployment, use an [operator profile for that network](/fdc-cli/reference/configuration/#context-and-credentials).

## Pick a different installer mode

Use the managed host service to start the roles in one config. For separate services, choose the control or worker mode and use the corresponding unit in the commands above. Give each listener one service owner.

| Installer mode | Unit | Config under the install directory |
| --- | --- | --- |
| `host` | `fdc-host.service` | `config/host.toml` |
| `control` | `fdc-control.service` | `config/control.toml` |
| `worker` | `fdc-worker.service` | `config/worker.toml` |
| `none` | Run roles yourself | Choose the role config to pass to its binary. |

The separate control and worker units pass the config file as the first argument to the corresponding binary.

Before stopping or restarting a service that’s handling requests, [drain its worker](/fdc-cli/networking-and-scale/hosts-and-hardware/). After a config change, restart the service and check `fdc status` again.
