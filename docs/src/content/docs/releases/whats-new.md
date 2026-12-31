---
title: What's new in v0.4.0
description: Unified CLI, client integrations, optional networking services and adapter workflows.
---

v0.4.0 brings host operations, model deployment, client sessions and optional components under the same `fdc` entry point.

| Area | What to try |
| --- | --- |
| Unified CLI | Create a managed host, deploy an immutable manifest and launch a client. See the [27-command reference](/fdc-cli/reference/cli/). |
| Integrations | Eight discoverable manifests cover client CLIs, Antigravity, MCP stdio and Python SDKs. See [integrations](/fdc-cli/integrations/). |
| Signed updates | Use `fdc update --check` or `--dry-run` to inspect an Ed25519-signed release manifest before installing. See [downloads](/fdc-cli/releases/downloads/). |
| Self-hosted relay | Keep enrollment bootstrap and inference circuits under your control. The three logical link roles are covered in the [relay guide](/fdc-cli/networking-and-scale/self-hosted-relay/). |
| Federated gateway | Use embedded loopback for clients or deploy the standalone gateway for cross-cell ingress and narrowed caller delegation. See [gateway and federation](/fdc-cli/networking-and-scale/federation-and-gateway/). |
| LoRA and aLoRA | Manage adapter residency and opt in to T6 effective prefix reuse on supported workers. See [elastic residency](/fdc-cli/adapters-and-routing/elastic-residency-and-alora/). |
| Adapter Toolkit | The optional Python toolkit implements T0–T5 conversion, rank and merge operations, and qualified transfer workflows. See the [toolkit guide](/fdc-cli/adapters-and-routing/adapter-toolkit/) for the current CLI boundary. |
| Hardware selection | Placement uses measured worker capabilities and available capacity across CPU, accelerators, host memory, storage and links. See [hosts and hardware](/fdc-cli/networking-and-scale/hosts-and-hardware/). |

The engine qualification ledger records automated coverage. WAN NAT behavior, physical heterogeneous multi-GPU, large SSD cold loads, gateway replica soak, object-store adapter soak, and multi-cell failure campaigns remain open physical qualification items. T6 remains opt-in pending matched real-model measurements. The CLI reference identifies command paths that currently stop at a missing service or client binding.

[View the v0.4.0 release on GitHub](https://github.com/0markill/fdc-cli/releases/tag/v0.4.0).
