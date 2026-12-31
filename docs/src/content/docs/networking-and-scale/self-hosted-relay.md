---
title: Self-hosted relay
description: Run an FDC relay when direct paths are unavailable.
---

FDC starts with relay mode `off`. Use a direct connection on one machine or a reachable LAN. For peers behind network boundaries, provision and advertise a self-hosted relay through the relevant host role configuration. The current `fdc create` accepts only `--relay off`.

## Understand the links

| Link | Purpose |
| --- | --- |
| Enrolling device to bootstrap listener | The device connects via server-authenticated TLS with a bootstrap reservation for enrollment. |
| Authority-side bootstrap peer | The authority-side peer attaches to the same bootstrap circuit so the enrollment exchange can cross the relay. |
| Enrolled peer to enrolled peer | Both inference legs attach to the inference listener with mTLS and a matching inference reservation. End-to-end inference data remains opaque to the relay. |

Bootstrap and inference use independent Ed25519 ticket issuers. Keep both legs of a circuit on the same relay instance. Use distinct relay endpoints and advertised identities when deploying multiple relays.

## Run the component

```sh
fdc relay serve --config ./relay.toml
# Or invoke the standalone component directly.
fdc-relay serve --config ./relay.toml
```

The CLI wrapper resolves `fdc-relay` beside the running `fdc` executable. If your installer placed it in a component subdirectory, invoke the standalone binary from there.

The relay config expects `relay_mode`, `bootstrap_listen`, `inference_listen`, `revocations_file` and the `[ceilings]`, `[tls]` and `[issuers]` tables. The advertised URL in `relay_mode` uses `tls://` or `https://` with an explicit port. The TLS fields are `certificate_pem`, `private_key_pem`, `inference_client_ca_pem`. Set `bootstrap` and `inference` issuer public keys separately. Relay ceilings bound active circuits, bootstrap reservations, byte rate, per-circuit buffers and idle time. On Unix, `SIGHUP` reloads the cumulative revocation file.

`fdc relay status` is exposed by the wrapper. The standalone parser currently supports serve only. Use supervisor logs and the bootstrap and inference socket checks to verify liveness and readiness.

For Kubernetes, follow the [relay deployment steps](/fdc-cli/deployment/kubernetes/#deploy-the-relay). The qualification ledger records live loopback nested TLS and mTLS coverage. WAN throughput and jitter across double NAT and carrier-grade NAT remain open qualification items.
