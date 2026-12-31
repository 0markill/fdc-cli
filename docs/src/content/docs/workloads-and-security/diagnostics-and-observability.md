---
title: Diagnostics and observability
description: Trace failures from local configuration to worker readiness and protocol behavior.
---

Work through the connection in order.

1. Run `fdc context show` and `fdc doctor` to confirm the selected context and client config.
2. Run `fdc status` for connected workers and ready deployment groups. Use `fdc host status` and `fdc models` for the associated records.
3. Run `fdc integrations inspect codex` to confirm the protocol. Check that the active context has an HTTPS `api-origin` and private `api-token`.
4. Run a protocol probe with a tool-capable deployed model. Use the exact public model name.

```sh
fdc doctor --integration codex --live --model my-model
```

The live probe checks for a streaming tool call from Responses, Chat Completions or Messages. For stdio integrations, use the [MCP initialize handshake](/fdc-cli/integrations/mcp-stdio/#verify-the-protocol). If the control connection works and the HTTP live probe fails, check the separate inference origin, its certificate and credentials, then whether the model and endpoint serve the selected protocol.

## OpenTelemetry GenAI

In control or worker config, set `[observability].enabled` and enable the signals you need. The templates ship with metrics, traces and logs disabled. Check collector compatibility with the selected transport and trace destinations. FDC exports telemetry asynchronously with bounded queues.

- Use Grafana with an OTLP-compatible collector and metrics/trace backends to compare GenAI server request duration and time to first token across deployments.
- Use Langfuse for GenAI operation traces routed through an appropriate collector.
- Use Apache SkyWalking with its OTLP ingestion to inspect service and worker traces.

Relevant metrics include `gen_ai.server.request.duration`, `gen_ai.server.time_to_first_token` and `gen_ai.server.time_per_output_token`. Keep `capture_llm_text = false` for content-free telemetry. Verify trace destinations and data retention before opting in to content capture. Inspect service logs through the [deployment guides](/fdc-cli/deployment/linux-systemd/) when a process is failing before telemetry starts.
