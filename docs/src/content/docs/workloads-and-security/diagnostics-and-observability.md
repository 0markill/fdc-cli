---
title: Diagnostics and observability
description: Find out why a request fails, and watch your cluster through metrics, traces, and logs.
---

If a client can’t reach FDC or get a reply, start with your local connection settings. Then check whether a worker is ready and whether your client can talk to the model.

## Check your connection and model

1. Run `fdc context show` to see which network you’ve selected. Run `fdc doctor` to check your local client configuration. Look for `Client configuration loaded`.
2. Run `fdc status` to see active worker sessions and which deployments have workers ready to serve. Add `--watch` to keep it refreshing while you make changes. Use `fdc host status` for worker details and `fdc models` for deployment details.
3. Run `fdc integrations inspect codex` to see which API format the Codex integration uses. Check that the active context has an HTTPS `api-origin` and a private `api-token`. See [context paths and permissions](/fdc-cli/reference/configuration/#context-and-credentials).

## Send a test request

Pick a ready model that supports tool calls. Use its public model name with `--model` and the client’s integration ID with `--integration`. Add `--live` to send a real request.

```sh
fdc doctor --integration codex --live --model my-model
```

Look for `Streaming tool call received`. The same check works with integrations that use Responses, Chat Completions, or Messages. For an integration that talks over standard input and output, use the [MCP initialize handshake](/fdc-cli/integrations/mcp-stdio/#verify-the-protocol).

If `fdc status` works and the test request fails, check the HTTPS address, certificate, and credentials for the inference API. Then confirm that the endpoint and model support your client’s API format.

## Check disk streaming

`fdcctl` from the host package shows which [disk-streaming enhancements](/fdc-cli/models/execution-and-tuning/#disk-streaming-acceleration) a worker can use and which ones each streaming stage selected:

```sh
fdcctl --config ~/.fdc/contexts/default/client.toml worker get WORKER_ID
```

`streaming_capability` lines show what the worker can use, and `streaming` lines show what each streaming stage selected. If one says `selected=false`, its `fallback` value can tell you why, such as `Slower`, `Stale`, or `Unfunded`. A stage that fits in memory has no `streaming` lines. See [what each fallback means](/fdc-cli/models/execution-and-tuning/#check-what-a-stage-selected).

## OpenTelemetry GenAI

OpenTelemetry is a standard format for metrics, traces, and logs, so FDC can send its data to the monitoring tools you already use. A trace shows each step of one request and how long it took. All of this is off in the config templates that come with FDC.

To turn it on, set `enabled = true` under `[observability]` in `control.toml` and `worker.toml`, along with `metrics_enabled`, `traces_enabled`, or `logs_enabled`. Then set `otlp_endpoint` to the address of your OpenTelemetry collector, the service that receives the data and passes it on. There's [a complete example of both files](#connect-your-own-cluster) below.

Your collector can forward the data to:

- **Grafana**, through a metrics store such as Prometheus and a trace store such as Tempo, to compare speed across deployments.
- **Langfuse**, to read the trace of each model request.
- **Apache SkyWalking**, to see the calls between control and your workers.

FDC sends telemetry in the background. If the collector falls behind and the queue fills up, FDC drops data instead of slowing down requests.

These three metrics tell you how fast replies are:

| Metric | What it measures |
| --- | --- |
| `gen_ai.server.request.duration` | The whole request, from start to finish |
| `gen_ai.server.time_to_first_token` | The wait before the reply starts |
| `gen_ai.server.time_per_output_token` | The gap between tokens once the reply is streaming |

:::note[Keep prompt text out of traces]
Leave `capture_llm_text = false` unless you intend to capture prompt or response text. Check the trace destination, access controls, and retention first.
:::

If a process fails before it can send telemetry, start with its [service logs](/fdc-cli/deployment/linux-systemd/#3-start-fdc-and-check-the-logs).

## Watch a cluster in local dashboards

The FDC repository comes with a set of dashboards you can run on your own machine. They show your nodes on a 3D map, along with every FDC metric, trace, and log. Try them with demo data first, or connect your own cluster. The dashboards don't need a Rust compiler or a model.

You need [Tilt](https://tilt.dev), Python 3, and Docker or Podman with Compose. Podman also needs `docker-compose`. If both engines are running, FDC uses Podman unless you set `FDC_CONTAINER_ENGINE=docker`.

```sh
git clone https://github.com/0markill/fdc-cli.git
cd fdc-cli
```

### Try it with demo data

```sh
tilt up -- --mode=demo
```

This fills the dashboards with a made-up cluster of three control servers, four workers, and a relay. You'll see requests split across workers, adapters loading, calls to an external provider, and all 34 FDC metrics, with logs to match.

Demo data stays apart from your own. It runs in a separate Compose project named `fdc-obs-demo-<id>`, doesn't open an OTLP port on your machine, and is labeled `deployment.environment.name = "showcase-demo"`.

### Connect your own cluster

1. Start the dashboards in `attach` mode, which is the default. They run in a Compose project named `fdc-obs-attach-<id>` and listen for OTLP on `127.0.0.1`, at port `4317` for gRPC and `4318` for HTTP.

   ```sh
   tilt up
   ```

2. Turn on `[observability]` in `control.toml`. Keep your own values for the four labels, from `environment` to `host_id`, and for the batch sizes.

   ```toml
   [observability]
   enabled = true
   metrics_enabled = true
   traces_enabled = true
   logs_enabled = true
   capture_llm_text = false
   trace_destinations = []
   transport = "grpc"
   otlp_endpoint = "http://127.0.0.1:4317"
   environment = "development"
   cluster_id = "fdc-local"
   control_group = "primary"
   host_id = "local-control"
   queue_capacity = 2048
   export_batch_size = 512
   export_timeout_millis = 5000
   metric_export_interval_millis = 10000
   ```

3. Do the same in `worker.toml`. Leave out `capture_llm_text`, which only control accepts. A worker's `host_id` and `cluster_id` go under `[deployment]`.

   ```toml
   [observability]
   enabled = true
   metrics_enabled = true
   traces_enabled = true
   logs_enabled = true
   transport = "grpc"
   otlp_endpoint = "http://127.0.0.1:4317"
   queue_capacity = 64
   export_batch_size = 16
   export_timeout_millis = 1000
   metric_export_interval_millis = 10000
   ```

4. Restart control and the worker so they read the new settings. If a role is running but nothing shows up, check its `[observability]` section for a setting that's missing or misspelled. FDC still starts, with telemetry turned off.

:::caution[Keep these ports on your machine]
Every port here listens on `127.0.0.1` only, and OTLP on `4317` and `4318` isn't encrypted. To send telemetry from a remote worker or a Kubernetes cluster, use an authenticated tunnel such as SSH port forwarding, or forward it from your cluster's own OpenTelemetry Collector over TLS.
:::

### Open the dashboards

| Open | What you'll see |
| --- | --- |
| [SkyWalking 3D map](http://127.0.0.1:8090/3d/map) | Your nodes in 3D, with requests per minute and the calls between them. Open a node for its processes, routes, traces, logs, and all 34 metrics. |
| [FDC Control Panel](http://127.0.0.1:3000/d/fdc-control-panel) in Grafana | All 34 metrics on one page, including control and etcd health, ready worker groups, dispatch decisions, and reply speed. It also shows whether prompt text capture is on. |
| [FDC Live Topology & Traces](http://127.0.0.1:3000/d/fdc-live-topology-traces) in Grafana | A live map of calls between services, p95 latency, and logs. Click a log line's `TraceID` to open the full trace. |
| [Prometheus alerts](http://127.0.0.1:9090/alerts) | `FdcFullTextTraceCaptureEnabled`, which fires while prompt text capture is on. |

SkyWalking and Grafana ask you to sign in. Tilt creates a password for each and saves them in `.fdc-observability/<mode>/secrets/credentials.txt`, where `<mode>` is `attach` or `demo`. Only your user can read the file, and Git ignores it.

### Choose what to run

If you're short on memory, start only the dashboards you need. SkyWalking takes about 1 GB, and the Grafana set takes about 600 MB. Both start by default.

```sh
# Everything: SkyWalking, Grafana, Prometheus, Tempo, and Loki
tilt up -- --stack=all --mode=demo

# SkyWalking and its 3D map only
tilt up -- --stack=skywalking --mode=attach

# Grafana, Prometheus, Tempo, and Loki only
tilt up -- --stack=grafana --mode=attach

# Group the 3D map by service instead of showing a cube for each node
tilt up -- --node-cubes=false
```

### Stop the dashboards

Click **`observability-down`** in the Tilt UI to stop the containers, including the demo data. Quitting Tilt on its own leaves them running. Stop one mode before you start the other, because both use the same dashboard ports.
