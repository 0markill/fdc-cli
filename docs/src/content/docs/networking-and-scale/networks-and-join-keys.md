---
title: Networks and join keys
description: Start a managed cell and understand the join-ticket and device command surfaces.
---

## Create a cell

A managed host config declares `[control]`, `[worker]`, or both. Configure the control’s authoritative etcd store and the worker’s endpoints before starting roles. On a LAN, set the appropriate listen and advertised addresses and provision the TLS identities for those peers.

```sh
fdc apply ./config/host.toml --dry-run
fdc create --config ./config/host.toml
fdc status
```

`apply --dry-run` checks the managed host document’s schema version and role sections and reports what it would start. See [host configuration](/fdc-cli/reference/configuration/).

## Invite and enroll a device

These are the CLI forms for the enrollment surface.

```sh
fdc invite create --ttl 3600 --max-uses 1 --approve-nodes --pool local --library shared
fdc invite list
fdc invite inspect TICKET_ID
fdc invite revoke TICKET_ID --revoke-devices

fdc join --key-file ./join-key.txt --role client
fdc join --stdin --role client+worker < ./join-key.txt
```

TTL is expressed in seconds. Repeat `--pool` and `--library` to name scopes. Roles are `client`, `worker` or `client+worker`, with `client` the default. Join reads a file, one stdin line, or `FDC_JOIN_KEY` when neither flag is supplied. Keep the ticket private.

On the control plane, the five-step redemption protocol verifies the ticket and secret, checks the operation ledger, stages signed identities, atomically publishes the grant and accounts for its use, then returns the durable outcome. Replays with the same operation and proof can recover the staged or published outcome. Client and worker credentials use separate principals.

:::caution[Current CLI enrollment]
The CLI validates the ticket’s encoding, expiry and requested role, then reports that pinned redemption support is required. Invite and device mutation commands currently return the missing identity-management RPC error. The engine protocol and the unified CLI bindings have separate implementation status.
:::

## Inspect and manage devices

```sh
fdc devices list
fdc devices inspect DEVICE_ID
fdc devices approve DEVICE_ID
fdc devices revoke DEVICE_ID
```

The current list and inspect commands delegate to worker list and get. Approval and revocation require the identity-management binding described above. For authority design and rollover, see [security and auth](/fdc-cli/workloads-and-security/security-and-auth/).
