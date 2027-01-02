---
title: Networks and join keys
description: Connect the machines on your LAN without typing an IP address, control who can join, and stay connected when addresses change.
---

Start an FDC network on one machine, then add others with a join key. On a LAN, you don't type an IP address or edit a config file. Trust and discovery are separate:

- **Trust.** The join key is the only trust anchor. It carries a fingerprint of your control service's public key, so a new device can check that it reached the right machine. Each key also sets what a device is allowed to do and how long the offer lasts.
- **Discovery.** mDNS finds control's current address on your LAN. It never establishes trust. Any machine on the network can answer an mDNS query, so FDC treats the answer as a hint and checks the server before it relies on it.

:::note[Windows]
Private credential storage for managed `fdc create` and for `fdc join` isn't implemented on Windows yet. The private store and context exchange in `fdc-connect` currently require Linux or macOS, so use one of those for the steps on this page. On Windows, you can still [run roles from config files you write](/fdc-cli/deployment/windows/).
:::

## Create a cell

Each FDC cluster, or cell, pairs a control service that manages coordination with workers that run models. On the machine that will run control:

```sh
fdc create --lan
```

Leave it running, and use a second terminal for the next steps. `--mdns` is another name for `--lan`. To use only some of this machine's network interfaces, name each one:

```sh
fdc create --lan --interface en0 --interface en1
```

Here's what `--lan` sets up:

| Part | What it does |
| --- | --- |
| A stable name | Control's TLS certificate covers `fdc-c-<control-uuid>.local`. The name stays the same when the IP address changes, so the certificate still matches. |
| Listeners | Control listens on `[::]`, which takes both IPv6 and IPv4 connections. On a machine that has only IPv4 or can't serve both from one listener, it uses `0.0.0.0`. |
| Interface check | Before TLS starts, control checks which network interface a connection arrived on, and only admits the ones in use for this network. |
| LAN announcement | Control announces `_fdc-control._tcp.local` over IPv4 and IPv6 mDNS. The TXT record holds `v=1` and `spki`, a hint about control's public key. The hint is advisory. Only the pin in the join key counts. |
| A separate peer CA | `peer-ca-cert.pem` covers the data connections between machines. It's separate from `ca-cert.pem`, which proves control's identity. |

To choose addresses, roles, or limits yourself, [write the host config](#write-the-host-config-yourself).

## Invite and enroll a device

Clients send requests and workers run models. A device joins as either or both, and each role gets its own credentials.

```mermaid
sequenceDiagram
  accTitle: How a device joins a network on a LAN
  accDescr: The operator creates the network and a join key, and shares the key privately. The new device finds control's address over mDNS, which is an unverified hint. It checks the server against the fingerprint in the key, sends a certificate request, and receives its own certificate. A reusable worker key also needs operator approval.
  actor operator as Operator
  participant control as Control
  participant device as New device
  operator->>control: fdc create --lan
  operator->>control: fdc invite create
  control-->>operator: Join key with the server's fingerprint
  operator->>device: Share the key privately
  device->>control: fdc join --lan looks up the .local name
  control-->>device: Address over mDNS, not yet verified
  device->>device: Check the server against the fingerprint
  device->>control: Certificate request, private key stays here
  control-->>device: Signed certificate and CAs
  opt Worker joined with a reusable key
    operator->>control: fdc devices approve
  end
  device->>control: Connect over mTLS
```

The device checks the fingerprint before sending anything, so a machine posing as your control service can't collect the key. [Security and auth](/fdc-cli/workloads-and-security/security-and-auth/#follow-a-certificate-from-join-to-revocation) follows the certificate after that.

### Create a join key

Run this on a machine with operator access, such as the one running control:

```sh
fdc invite create --role client+worker
```

Use `client` for a device that only sends requests, or `worker` for one that only runs models. FDC shows the key once. Anyone who has it can join until it expires or runs out of uses, so share it privately.

To narrow a key, set its lifetime in seconds with `--ttl` and the number of uses with `--max-uses`. Repeat `--pool` or `--library` to include more than one.

```sh
fdc invite create --ttl 3600 --max-uses 1 --role client+worker --pool local --library shared
fdc invite list
fdc invite inspect INVITE_ID
fdc invite revoke INVITE_ID --revoke-devices
```

### See what's on your LAN (optional)

To check that the new device can see control, run this on it:

```sh
fdc discover lan
```

**The results are unverified hints.** Any machine on the LAN can announce itself as FDC control, so a name, address, or `spki` value in this list proves nothing. FDC verifies control when you join with a join key. You don't need to copy anything from the list. For JSON output and filters, see [fdc discover lan](/fdc-cli/reference/cli/#fdc-discover-lan).

### Join

On the new device, save the key to a file, then join with a role it grants:

```sh
fdc join --lan --key-file ./join-key.txt --role client+worker
```

`--role` can be `worker`, `client`, or `client+worker`, and defaults to `client`. `--mdns` is another name for `--lan`, and you can repeat `--interface <name>` to search only some interfaces.

FDC looks up control's `.local` name over mDNS. It connects only on the bootstrap port from the join key, `7447`, and checks the server's TLS key against the key's pinned fingerprint. A false mDNS answer can make the join fail, but it can't connect you to someone else's control service.

Without `--lan`, FDC connects to the address written in the key. Use that when control has an address the device can already reach, such as a DNS name. You can also pass the key on stdin with `--stdin`, or in `FDC_JOIN_KEY` if you omit both input flags:

```sh
fdc join --stdin --role client < ./join-key.txt
```

Joining fills an empty context. If yours already holds a connection, name a new one, as in `fdc --context office join`. FDC saves these files in `~/.fdc/contexts/<name>/`:

| Files | Saved for | What they do |
| --- | --- | --- |
| `client.toml`, `ca-cert.pem` | Every device | How to reach control, and the certificate that proves you reached the right network |
| `peer-ca-cert.pem` | Devices that join with `--lan` | The separate CA for data connections between machines |
| `client-cert.pem`, `client-key.pem`, `server-name`, `api-origin` | Clients | The client's identity and the API address. `fdc run` works from here. |
| `worker-cert.pem`, `worker-key.pem` | Workers | The worker's identity when it connects to control |

With `--lan`, `client.toml` uses `schema_version = 2` and has a `[discovery]` table with `mode = "mdns"`, so this device can [find control again](#when-addresses-change) if its address changes.

### Start a worker after it joins

When a device joins with `--role worker` or `--role client+worker`, FDC also writes a config that runs just a worker. It goes in `~/.fdc/hosts/default/`, or a folder named after your context:

| File or folder | What it's for |
| --- | --- |
| `host.toml` | Starts the worker, and no control service |
| `worker.toml` | Holds a new worker ID, the label `pool = "local"`, how to find control, and the certificates from joining |
| `models/` | Model files for this worker |

Make sure the worker can read the model files the deployment names, then start it. After `fdc join --lan`, there are no addresses to edit:

```sh
fdc host start --config ~/.fdc/hosts/default/host.toml
```

If `fdc join` printed `(worker approval pending)`, [approve the worker](#inspect-and-manage-devices) so it can take work. A single-use worker key skips that step unless you created it with `--approve-nodes`.

`fdc join --lan` puts these settings in `worker.toml`:

| Setting | What it does |
| --- | --- |
| `control.mode = "mdns"` | Finds control over mDNS |
| `control.trusted_hosts` | Names the control hosts this worker may connect to |
| `network.address_selection = "route_to_control"` | Uses whichever local address this machine reaches control from |
| `security.peer_trust_bundle_ref` | Points to `peer-ca-cert.pem` for data connections |

If you joined without `--lan`, the generated addresses only work on the same machine. [Set the worker's address](#set-the-workers-address-yourself) before you start it on a separate one.

Hosts made with `fdc create --model` send requests to approved workers that have the `pool = "local"` label, so you don't have to list the worker in `policy.toml`.

## When addresses change

On a network set up with `--lan`, a new IP address from your router doesn't mean joining again or editing a file.

- **Control** listens on a wildcard address and refreshes the interfaces it admits while it runs, so it keeps working through a DHCP renewal.
- **Workers** work out again which local address and interface reach control. They reopen their listeners there and send control the new addresses.
- **Clients**, including `fdc run`, follow control to its new address over mDNS.

### IPv4, IPv6, and link-local addresses

When the operating system supports it, a control machine with both IPv4 and IPv6 serves IPv6-only and IPv4 devices at the same time. Control only advertises the address families that all its listeners cover, so devices aren't sent to an address nothing is listening on.

An IPv6 link-local address, which starts with `fe80::`, needs a zone ID such as `%en0` that only makes sense on one machine. Each worker works out its own zone and never sends it to other machines.

On the control machine itself, your local context connects over loopback. It uses IPv4 or IPv6 to match the listener saved in control's config, whatever state your network interfaces are in.

## Inspect and manage devices

List the devices that have joined, then use an ID from the list to inspect one.

```sh
fdc devices list
fdc devices inspect DEVICE_ID
```

Approve a pending worker, or revoke a device to cut off its access:

```sh
fdc devices approve DEVICE_ID
fdc devices revoke DEVICE_ID
```

## Advanced: manual configuration

You don't need this section for a standard LAN. Use it to choose addresses yourself, add mDNS to a host you configured by hand, or find control through your own DNS.

### Write the host config yourself

In [your host configuration](/fdc-cli/reference/configuration/), add a `[control]` section, a `[worker]` section, or both. Point control at its etcd database and tell each worker how to reach control. Set where each service listens and which address it announces, and [give each service the TLS credentials it needs](/fdc-cli/reference/configuration/#switch-control-to-mtls-and-let-devices-join). Control's certificate has to cover the address that workers connect to.

Check the file before you start anything. If it includes both roles, this prints `Would start control, worker`.

```sh
fdc apply ./config/host.toml --dry-run
```

Start the services with your host config. From another terminal, check your current connection for workers and model readiness.

```sh
fdc create --config ./config/host.toml
fdc status
```

### Set the worker's address yourself

If a worker joined without `--lan` and runs on a separate machine, edit these lines in the `[network]` table of its `worker.toml`. Replace `10.0.0.12` with this machine's own address:

```toml
transports = [{ transport = "quic", listen = "0.0.0.0:7445", advertise = "10.0.0.12:7445" }]
libp2p_bind = "0.0.0.0:7446"
libp2p_advertise = "10.0.0.12:7446"
```

Control and your other workers need reachable addresses too. A fixed address like this doesn't follow DHCP changes, so reserve it on your router or update the file when it changes.

### Write the worker config yourself

FDC never replaces a host folder that's already there. In that case, the device still joins, and `fdc join` tells you that it left the files alone. To add the worker to your own config, start from the `worker.toml` template in the engine package and set these fields:

```toml
schema_version = 2
worker_id = "WORKER_UUID"

[identity]
peer_key_ref = "file:worker-peer.key"

[control]
mode = "static"
endpoints = ["https://control.example.org:7443"]

[security]
mode = "mtls"
certificate_ref = "file:/home/you/.fdc/contexts/default/worker-cert.pem"
private_key_ref = "file:/home/you/.fdc/contexts/default/worker-key.pem"
trust_bundle_ref = "file:/home/you/.fdc/contexts/default/ca-cert.pem"
```

Use the `endpoint` from `client.toml` as the control address. If you joined with `--lan`, use the [mDNS settings](#lan-auto-discovery-mdns) in place of `mode = "static"`. Give every worker its own `worker_id`, a UUIDv7, and its own peer key, a file of 32 random bytes:

```sh
(umask 077; head -c 32 /dev/urandom > worker-peer.key)
```

Point the `[worker]` section of your host config at this file, then run `fdc host start --config ./config/host.toml`.

### LAN auto-discovery (mDNS)

**Workers find each other automatically.** Authorized workers on the same LAN discover one another over `libp2p` mDNS, so you don't list the IP addresses of sibling workers. They ignore any peer that isn't authorized.

**Finding control is a setting.** `fdc create --lan` and `fdc join --lan` turn it on for you. In a `control.toml` you wrote yourself, add this to the existing `[advertise]` table:

```toml
[advertise]
mdns_service = "_fdc-control._tcp.local"
# mdns_interfaces = ["en0"]   # Optional. Announce on these interfaces only.
```

Then add these lines to the matching tables in each worker's `worker.toml`. Remove `endpoints`, which isn't allowed with `mode = "mdns"`:

```toml
[control]
mode = "mdns"
service = "_fdc-control._tcp.local"
trusted_hosts = ["fdc-c-CONTROL_UUID.local"]   # Control's name, as in its certificate.

[network]
address_selection = "route_to_control"
# interfaces = ["en0"]                         # Optional. Use these interfaces only.

[security]
peer_trust_bundle_ref = "file:/home/you/.fdc/contexts/default/peer-ca-cert.pem"
```

Workers still authenticate to control over mTLS with the certificates from `fdc join` or your own CA, so an untrusted machine on the same Wi-Fi can't join your cluster. For a complete file to compare with, open the `worker.toml` that `fdc join --lan` writes. The [configuration reference](/fdc-cli/reference/configuration/#set-up-lan-discovery-by-hand) describes each setting.

mDNS uses multicast on UDP port 5353 and only works within one LAN. On a network with managed DNS, set `mode = "dns_srv"` and point `service` at your SRV record instead. The [worker configuration](/fdc-cli/reference/configuration/#worker) shows all three modes.
