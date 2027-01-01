---
title: Self-hosted relay
description: Connect FDC devices across home, office, or cloud networks through a relay you run.
---

Run a relay you control when your FDC devices can't reach each other directly. For example, a worker on your home Wi-Fi and a cloud machine can both reach a relay even when their firewalls block direct connections.

FDC uses direct connections by default. The current `fdc create` accepts only `--relay off`. To use a relay, set and advertise its addresses in the host role configs.

## Understand the links

Your relay listens at one address for devices joining the cluster and another for model traffic. When a device joins, it checks the relay's TLS certificate. The cluster's control side connects to the same relay to complete the exchange.

For model requests, both ends present certificates and matching permission for the relay connection. Your devices encrypt model traffic end to end, so the relay passes it along without reading prompts or replies. Use separate ticket-signing keys for joining devices and for model traffic.

If you run more than one relay, give each its own address and advertised identity. Both ends of any one connection must reach the same relay instance.

## Run the component

Set up `relay.toml` on a machine your devices can reach.

| Setting | What to put there |
| --- | --- |
| `relay_mode` | The advertised address for devices joining the cluster. Use `tls://` or `https://` and include the port. |
| `bootstrap_listen` and `inference_listen` | The addresses to bind for joining devices and model traffic. |
| `revocations_file` | The file that tracks all revoked permissions. On Unix, send `SIGHUP` to reload it. |
| `[tls]` | Set `certificate_pem` and `private_key_pem` for the relay. Set `inference_client_ca_pem` to the CA that verifies client certificates for model traffic. |
| `[issuers]` | Set separate `bootstrap` and `inference` public keys so the relay can verify each kind of ticket. |
| `[ceilings]` | Limit active connections, reserved slots for devices joining, byte rate, per-connection buffers, and idle time. See the [relay config reference](/fdc-cli/reference/configuration/#relay) for the field names. |

Start the relay in the foreground. The wrapper looks for `fdc-relay` beside the running `fdc` executable.

```sh
fdc relay serve --config ./relay.toml
```

If your installer put the relay in a subdirectory, run the standalone binary from there. It starts the same service.

```sh
fdc-relay serve --config ./relay.toml
```

Check the service logs and confirm that both listeners accept connections from the networks that need them.

:::note
`fdc relay status` queries the owner-only `0o600` local `admin_socket` (set `FDC_RELAY_CONFIG` or pass `--config` to `fdc-relay status`) and reports `serving` (with aggregate JSON counters), `disabled`, or `configured_unreachable`. For Kubernetes TCP probes, see the [relay deployment example](/fdc-cli/deployment/kubernetes/#deploy-the-relay).
:::
