---
title: Networks and join keys
description: Start an FDC cluster, check connected workers, and learn how join keys work.
---

Start an FDC cluster on one machine or connect workers across your network. A join key lets you invite a device and choose what it can do.

## Create a cell

A *cell* is one FDC cluster. Its control service manages the cluster, and its workers run models. You can run both on the same machine.

In [your host configuration](/fdc-cli/reference/configuration/), add a `[control]` section, a `[worker]` section, or both. Point control at its etcd database and tell each worker how to reach control. On a LAN, set where each service listens and which address it announces. Give each service the TLS credentials it needs to connect.

Preview which services FDC would start. If your file includes both roles, the preview prints `Would start control, worker`.

```sh
fdc apply ./config/host.toml --dry-run
```

Start the services with your host config. From another terminal, check your current connection for workers and model readiness.

```sh
fdc create --config ./config/host.toml
fdc status
```

## Invite and enroll a device

An invite can expire, limit how many times it can be used, and share access to specific pools or libraries. Clients send requests and workers run models. A device can join as either or both, and each role gets its own credentials. Keep the join key private.

:::note
Invites and joining devices from the CLI are coming in a future release. Today, the join command checks the key's format, expiry, and allowed roles.
:::

These are the CLI forms for creating, checking, and revoking an invite. Set the lifetime in seconds with `--ttl` and the number of uses with `--max-uses`. Repeat `--pool` or `--library` to include more than one.

```sh
fdc invite create --ttl 3600 --max-uses 1 --approve-nodes --pool local --library shared
fdc invite list
fdc invite inspect TICKET_ID
fdc invite revoke TICKET_ID --revoke-devices
```

For a join request, `--role` accepts `client`, `worker`, or `client+worker` and defaults to `client`. You can read a key from a file, one line of stdin, or `FDC_JOIN_KEY` if you omit both input flags.

```sh
fdc join --key-file ./join-key.txt --role client
fdc join --stdin --role client+worker < ./join-key.txt
```

## Inspect and manage devices

List the workers visible to your connection, then use a worker ID from the list to inspect it.

```sh
fdc devices list
fdc devices inspect DEVICE_ID
```

:::note
Approving and revoking devices from the CLI are coming in a future release. See [security and auth](/fdc-cli/workloads-and-security/security-and-auth/) for how FDC manages device access.
:::

```sh
fdc devices approve DEVICE_ID
fdc devices revoke DEVICE_ID
```
