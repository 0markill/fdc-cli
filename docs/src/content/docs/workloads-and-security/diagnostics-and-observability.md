---
title: Diagnostics and observability
description: Trace failures from local configuration to worker readiness and protocol behavior.
---

If a client can’t reach FDC or get a reply, start with your local connection settings. Then check whether a worker is ready and whether your client can talk to the model.

## Check your connection and model

1. Run `fdc context show` to see which network you’ve selected. Run `fdc doctor` to check your local client configuration. Look for `Client configuration loaded`.
2. Run `fdc status` to see connected workers and which deployments have workers ready to serve. Use `fdc host status` for worker details and `fdc models` for deployment details.
3. Run `fdc integrations inspect codex` to see which API format the Codex integration uses. Check that the active context has an HTTPS `api-origin` and a private `api-token`. See [context paths and permissions](/fdc-cli/reference/configuration/#context-and-credentials).

## Send a test request

Pick a ready model that supports tool calls. Use its public model name with `--model` and the client’s integration ID with `--integration`. Add `--live` to send a real request.

```sh
fdc doctor --integration codex --live --model my-model
```

Look for `Streaming tool call received`. The same check works with integrations that use Responses, Chat Completions, or Messages. For an integration that talks over standard input and output, use the [MCP initialize handshake](/fdc-cli/integrations/mcp-stdio/#verify-the-protocol).

If `fdc status` works and the test request fails, check the HTTPS address, certificate, and credentials for the inference API. Then confirm that the endpoint and model support your client’s API format.

## OpenTelemetry GenAI

Use OpenTelemetry to track request speed or follow a request across services. The shipped control and worker templates start with metrics, traces, and logs disabled.

In the control or worker config, turn on `[observability].enabled`, then enable the signals you want. Use a collector that supports your selected transport and destinations. FDC sends data in the background through queues with fixed capacity.

- With Grafana, send data through an OTLP-compatible collector to your metrics and trace backends. Compare request duration and the wait for the first token across deployments.
- With Langfuse, send GenAI request traces through a compatible collector.
- With Apache SkyWalking, use its OTLP ingestion to inspect service and worker traces.

Look for `gen_ai.server.request.duration` for total request time, `gen_ai.server.time_to_first_token` for the wait before the reply starts, and `gen_ai.server.time_per_output_token` for the pace of the reply.

:::note[Keep prompt text out of traces]
Leave `capture_llm_text = false` unless you intend to capture prompt or response text. Check the trace destination, access controls, and retention first.
:::

If a process fails before it can send telemetry, start with its [service logs](/fdc-cli/deployment/linux-systemd/#3-start-fdc-and-check-the-logs).
