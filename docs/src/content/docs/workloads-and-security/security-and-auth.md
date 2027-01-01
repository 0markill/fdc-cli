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

## Logging and release trust

FDC keeps prompts and responses out of logs, metrics, and standard traces. If you explicitly opt in to text capture, matching traces can include that content. Check who can access the trace destination and how long it keeps data before enabling capture. See [OpenTelemetry settings](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai).

CLI updates are signed separately from the certificates your network uses. The updater checks the release manifest against a trusted Ed25519 publisher key, then checks the downloaded files against the manifest before installing them. See [how to verify a release](/fdc-cli/releases/downloads/#verify-before-installing).
