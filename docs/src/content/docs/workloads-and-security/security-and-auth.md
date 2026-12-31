---
title: Security and auth
description: Understand trust separation, rollover, revocation, credential storage and signed releases.
---

## Six trust domains

| Domain | Authority |
| --- | --- |
| Endpoint server | Server authentication and control-initiated data-plane client authentication. |
| Privileged management | Operator and scheduler identities with administrative scope. |
| Enrollment | Separate enrolled client and worker principals. |
| Control mesh | Control-to-control peer RPC and settlement. |
| Authoritative store | etcd trust for authoritative state. |
| Artifact commitment | Dedicated signing trust for artifact range-list commitments. |

Use development credentials and cleartext development listeners only on a local development cell. For enrolled worker connections, the two-step TLS check first validates the issued leaf and authenticated server name through the CA chain, then binds the peer to the expected enrolled credential. Authorization still applies to the assigned holder and connection path.

Worker certificate rollover stages the next credential, waits for required peer acknowledgements or stale-authority fencing, activates the next generation and retires the previous credential. The revocation barrier coordinates fresh authority checks and tracks active streams against presence leases. A stale gateway projection cannot restore revoked authority or take over a home cell.

## Tokens and local credentials

```sh
fdc token create --ttl 3600
fdc token list
fdc token revoke TOKEN_ID
```

These token forms currently require an identity-management RPC binding in the unified CLI. Client launch sessions use their own short-lived loopback tokens. Keep those tokens out of persistent plugin configuration.

Credential storage is behind a keychain interface. The current Unix CLI uses an owner-only file backend and checks permissions on credential files. On platforms where this backend returns `OS keychain required`, the operation needs a platform keychain implementation. See [context configuration](/fdc-cli/reference/configuration/#context-and-credentials) for paths and permissions.

## Logging and release trust

Prompt and response content stay out of logs, metrics and ordinary traces. FDC supports explicitly opted-in text capture in eligible traces. Review the configured destination and retention before enabling it. See [observability](/fdc-cli/workloads-and-security/diagnostics-and-observability/#opentelemetry-genai).

Release signing uses Ed25519 independently of cell identities. Authenticate the release manifest with a trusted publisher key and verify archive digests before replacement. See [release verification](/fdc-cli/releases/downloads/#verify-before-installing).
