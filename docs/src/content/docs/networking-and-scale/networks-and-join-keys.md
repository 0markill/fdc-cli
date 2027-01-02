---
title: Networks and join keys
description: Start an FDC cluster, add devices with join keys, and let workers find each other and control on your LAN.
---

Start an FDC cluster on one machine, then add devices. Trust and discovery are separate steps:

- **Trust.** A join key enrolls a device once and gives it its own certificates. Each key sets what a device is allowed to do and how long the offer lasts.
- **Discovery.** Once authorized, workers find each other on the LAN automatically. They can find control through [LAN mDNS](#lan-auto-discovery-mdns), DNS SRV, or a static address.

## Create a cell

Each FDC cluster pairs a control service that manages coordination with workers that run models. Both run on one machine if you want them to.

In [your host configuration](/fdc-cli/reference/configuration/), add a `[control]` section, a `[worker]` section, or both. Point control at its etcd database and tell each worker how to reach control. On a LAN, set where each service listens and which address it announces. Give each service the TLS credentials it needs to connect.

Check the file before you start anything. If it includes both roles, this prints `Would start control, worker`.

```sh
fdc apply ./config/host.toml --dry-run
```

Start the services with your host config. From another terminal, check your current connection for workers and model readiness.

```sh
fdc create --config ./config/host.toml
fdc status
```

## Invite and enroll a device

Clients send requests and workers run models. A device joins as either or both, and each role gets its own credentials.

```mermaid
sequenceDiagram
  accTitle: How a device joins a network
  accDescr: The operator creates the network and a join key, and shares the key privately. The new device checks the server against the fingerprint in the key, sends a certificate request, and receives its own certificate. A reusable worker key also needs operator approval.
  actor operator as Operator
  participant control as Control
  participant device as New device
  operator->>control: fdc create
  operator->>control: fdc invite create
  control-->>operator: Join key with the server's fingerprint
  operator->>device: Share the key privately
  device->>control: fdc join
  device->>device: Check the server against the fingerprint
  device->>control: Certificate request, private key stays here
  control-->>device: Signed certificate and CA
  opt Worker joined with a reusable key
    operator->>control: fdc devices approve
  end
  device->>control: Connect over mTLS
```

The join key carries a fingerprint of the server's public key. The device checks it before sending anything, so a machine posing as your control service can't collect the key. [Security and auth](/fdc-cli/workloads-and-security/security-and-auth/#follow-a-certificate-from-join-to-revocation) follows the certificate after that.

Create a key on a machine with operator access. Set what it grants with `--role`, its lifetime in seconds with `--ttl`, and the number of uses with `--max-uses`. Repeat `--pool` or `--library` to include more than one.

```sh
fdc invite create --ttl 3600 --max-uses 1 --role client+worker --pool local --library shared
fdc invite list
fdc invite inspect INVITE_ID
fdc invite revoke INVITE_ID --revoke-devices
```

FDC shows the key once. Anyone who has it can join until it expires or runs out of uses, so share it privately.

On the new device, join with a role the key grants. `--role` defaults to `client`. FDC reads the key from a file, one line of stdin, or `FDC_JOIN_KEY` if you omit both input flags.

```sh
fdc join --key-file ./join-key.txt --role client
fdc join --stdin --role client+worker < ./join-key.txt
```

Joining fills an empty context. If yours already holds a connection, name a new one, as in `fdc --context office join`. FDC saves these files in `~/.fdc/contexts/<name>/`:

| Files | Saved for | What they do |
| --- | --- | --- |
| `client.toml`, `ca-cert.pem` | Every device | The control address, and the certificate that proves you reached the right network |
| `client-cert.pem`, `client-key.pem`, `server-name`, `api-origin` | Clients | The client's identity and the API address. `fdc run` works from here. |
| `worker-cert.pem`, `worker-key.pem` | Workers | The worker's identity when it connects to control |

### Start a worker after it joins

When a device joins with `--role worker` or `--role client+worker`, FDC also writes a config that runs just a worker. It goes in `~/.fdc/hosts/default/`, or a folder named after your context:

| File or folder | What it's for |
| --- | --- |
| `host.toml` | Starts the worker, and no control service |
| `worker.toml` | Holds a new worker ID, the label `pool = "local"`, your control's address, and the certificates from joining |
| `models/` | Model files for this worker |

Hosts made with `fdc create --model` send requests to approved workers that have the `pool = "local"` label, so you don't have to list the worker in `policy.toml`.

The generated addresses only work on the same machine. If this worker runs on a separate machine, edit these lines in the `[network]` table of its `worker.toml` first. Replace `10.0.0.12` with this machine's own address:

```toml
transports = [{ transport = "quic", listen = "0.0.0.0:7445", advertise = "10.0.0.12:7445" }]
libp2p_bind = "0.0.0.0:7446"
libp2p_advertise = "10.0.0.12:7446"
```

Control and your other workers need reachable addresses too, and control's certificate has to cover the address that workers connect to. Make sure the worker can read the model files the deployment names, then start it:

```sh
fdc host start --config ~/.fdc/hosts/default/host.toml
```

If `fdc join` printed `(worker approval pending)`, [approve the worker](#inspect-and-manage-devices) so it can take work. A single-use worker key skips that step unless you created it with `--approve-nodes`.

#### Write the worker config yourself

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

Use the `endpoint` from `client.toml` as the control address. Give every worker its own `worker_id`, a UUIDv7, and its own peer key, a file of 32 random bytes:

```sh
(umask 077; head -c 32 /dev/urandom > worker-peer.key)
```

Point the `[worker]` section of your host config at this file, then run `fdc host start --config ./config/host.toml`.

### LAN auto-discovery (mDNS)

mDNS finds addresses on your LAN. It doesn't grant access. Workers still authenticate to control over mTLS with the certificates from `fdc join` or your own CA, so an untrusted machine on the same Wi-Fi can't join your cluster.

**Workers find each other automatically.** Authorized workers on the same LAN discover one another over `libp2p` mDNS, so you don't list the IP addresses of sibling workers. They ignore any peer that isn't authorized.

**Workers can find control too.** `fdc join` writes `mode = "static"` with control's address by default, so you turn this on yourself. In `control.toml`, add this line to the existing `[advertise]` table to announce control on the LAN:

```toml
[advertise]
mdns_service = "_fdc-control._tcp.local"
```

In each worker's `worker.toml`, set `[control]` to look for the same name. Remove `endpoints`, which isn't allowed with `mode = "mdns"`:

```toml
[control]
mode = "mdns"
service = "_fdc-control._tcp.local"
```

Control and each worker still need [addresses that other machines can reach](#start-a-worker-after-it-joins) in their own configs.

Control discovery uses multicast on `224.0.0.251:5353` and only works within one LAN. On a network with managed DNS, set `mode = "dns_srv"` and point `service` at your SRV record instead. The [worker configuration](/fdc-cli/reference/configuration/#worker) shows all three modes.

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
