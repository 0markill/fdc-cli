---
title: Security and auth
description: Understand trust separation, rollover, revocation, credential storage and signed releases.
---

FDC uses encrypted connections and separate credentials for the devices and services that run your models. This guide explains what FDC checks, where your credentials live, and how to keep prompt text out of telemetry.

## Encrypted connections

Use TLS for networked deployments. FDC checks that the server certificate comes from a trusted issuer and matches the server name you connect to. With mutual TLS (mTLS), both sides present a certificate. For enrolled workers, FDC also checks that the certificate belongs to the expected worker and that the worker can use that connection.

Keep cleartext listeners and development credentials on a local development network.

## Six trust domains

FDC gives different jobs separate credentials so a key for one job carries only that job’s permissions.

| Credentials for | What they’re used for |
| --- | --- |
| Service endpoints | Prove a server’s identity and authenticate control when it opens a connection to a worker. |
| Operators and schedulers | Authorize administrative actions. |
| Enrolled devices | Identify clients and workers separately, even when one device does both jobs. |
| Control servers | Authenticate control servers when they talk to each other. |
| etcd | Protect access to the database that holds network records. |
| File signing | Verify signed lists of byte ranges used to check model files. |

## Follow a certificate from join to revocation

```mermaid
sequenceDiagram
  accTitle: The life of a device certificate
  accDescr: A device checks the server's pinned key, redeems its join key, and receives a certificate for mutual TLS. Renewal issues a second certificate while the first keeps working, and activating the second retires the first. Revoking the device ends its access.
  actor operator as Operator
  participant control as Control
  participant device as Device
  operator->>control: fdc create, then fdc invite create
  control-->>operator: Join key with the server key's SPKI pin
  operator->>device: Share the key privately
  Note over device: fdc join
  device->>control: Open TLS and check the pin
  device->>control: Join key and certificate request
  control-->>device: Signed certificate and CA
  device->>control: Requests over mTLS
  Note over control,device: Renewal
  device->>control: New certificate request over the current connection
  control-->>device: Next certificate, staged
  Note over device: Current certificate keeps working
  device->>control: Activate, using the next certificate
  Note over control: Old certificate retired
  Note over operator,device: Revocation
  operator->>control: fdc devices revoke
  control--xdevice: Access ends, open streams included
```

The device creates its private key and keeps it. Only the certificate request travels to control. If the server's key doesn't match the pin, the join stops before the device sends its secret.

Certificates from `fdc create` last 24 hours. Set the lifetime with `client_credential_ttl_seconds` and `worker_credential_ttl_seconds` in the [control config](/fdc-cli/reference/configuration/#control).

## Rotate worker certificates while serving

FDC can rotate an enrolled worker’s certificate without planned downtime. It prepares the new certificate while the old one still serves traffic. Before switching, FDC waits for the peers that need to acknowledge the new certificate or blocks peers whose authorization has gone stale. It then activates the new certificate and retires the old one.

If you revoke a credential, FDC rechecks permissions and tracks open streams against time-limited connection records. A gateway’s cached view can help it route requests. Permission still comes from the cluster that owns the deployment, so a stale gateway cannot restore revoked access.

## Tokens and local credentials

The CLI uses a local keychain interface to store credentials. On Unix, its keychain backend uses owner-only files and checks their permissions before reading them. On platforms where you see `OS keychain required`, that operation needs a platform keychain backend. See [context paths and permissions](/fdc-cli/reference/configuration/#context-and-credentials).

When you launch a client with `fdc run`, FDC gives it a short-lived token for the local connection. Keep that token out of permanent plugin settings. A standalone gateway returns short-lived tokens scoped to a single request and destination.

### Manage access tokens

Create, list, and revoke scoped API bearer tokens against control's authenticated `api_https` listener. The time to live, set with `--ttl`, is in seconds.

```sh
fdc token create --ttl 3600
fdc token list
fdc token revoke TOKEN_ID
```

### Tokens for hosted decisions

When a route uses a [decision model hosted on your cluster](/fdc-cli/networking-and-scale/federation-and-gateway/#host-the-decision-model-on-your-own-cluster), the gateway doesn't use a key of its own. It derives a child token from the caller's token, with a scope called `DecisionScoring`. The child can never do more than the caller:

- **One job.** It works only on `POST /v1/systemone`, for one `choice` question to one decision model, for one route on one cluster. It can't run a normal request or use an outside provider. A token for running a request can't be used to score one.
- **A short life.** It ends at the earliest of the provider's `timeout_ms`, the gateway's `delegation_ttl_seconds`, and the caller's own expiry.
- **Revoked with the caller.** While the model runs, the caller's home cluster records the decision as one of their active streams. `fdc devices revoke` ends it like any other. Access is checked again before the scores are released and before the gateway hands out a target, so a caller revoked partway through gets `401`.
- **Its own operation ID.** A decision gets a new `decision_op_id`. It doesn't use up the caller's `op_id`, so the real request can still run once. Sending that request a second time gets `409`.

The model sees only the hints you list in `routing_hint_keys`, and numbers in place of candidate names. Private requests can use a hosted decision model. They skip every other decision provider unless its endpoint is a loopback IP address, `127.0.0.1` or `[::1]`.

## Logging and release trust

FDC keeps prompts and responses out of logs, metrics, and standard traces. If you explicitly opt in to text capture, matching traces can include that content. Check who can access the trace destination and how long it keeps data before enabling capture. See [OpenTelemetry settings](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai).

CLI updates are signed separately from the certificates your network uses. The updater checks the release manifest against a trusted Ed25519 publisher key, then checks the downloaded files against the manifest before installing them. See [how to verify a release](/fdc-cli/releases/downloads/#verify-before-installing).
