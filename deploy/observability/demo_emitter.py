#!/usr/bin/env python3
"""Continuous full-fidelity FDC OTLP showcase emitter for `--mode=demo`.

Runs inside the Compose-private demo network (`http://otel-collector:4318`) with
stdlib Python 3 only (zero pip/uv/Rust dependencies):
- Emits all 34 registered instruments from `observability/metric-coverage.yaml`
  with exact names, cumulative temporality, production histogram boundaries,
  bounded attributes, and coherent per-control vs fleet-wide ownership:
  * 3 serving controls (each reporting 1 local serving node -> sum = 3)
  * 5 worker sessions distributed [2, 2, 1] across controls (-> sum = 5)
- Derives every trace, metric, and structured log from the same simulated
  request outcome (hosted single/split-stage inference, external fallback, or
  overloaded HTTP 503 with retry-after) so traces, metrics, and logs never
  contradict each other.
- Strictly tagged `deployment.environment.name=showcase-demo` and
  `fdc.cluster.id=fdc-showcase` (content-free: never emits prompt text).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import signal
import sys
import time
import urllib.error
import urllib.request

CLUSTER_ID = "fdc-showcase"
ENV_NAME = "showcase-demo"
CONTROL_GROUP = "primary"
FDC_VERSION = "0.4.0"

# Exact histogram boundaries from crates/fdc-observability/src/dispatch.rs
REQUEST_DURATION_BUCKETS = [
    0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28, 2.56, 5.12, 10.24, 20.48, 40.96, 81.92,
]
CLIENT_TOKEN_BUCKETS = [
    1.0, 4.0, 16.0, 64.0, 256.0, 1024.0, 4096.0, 16384.0, 65536.0, 262144.0, 1048576.0,
    4194304.0, 16777216.0, 67108864.0,
]
FIRST_TOKEN_BUCKETS = [
    0.001, 0.005, 0.01, 0.02, 0.04, 0.06, 0.08, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0,
]
PER_OUTPUT_TOKEN_BUCKETS = [
    0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 2.5,
]
DISPATCH_BUCKETS = [0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0]
RETRY_AFTER_BUCKETS = [1.0, 2.0, 5.0, 10.0, 30.0]

# (host_id, instance_id, ip, http_port, grpc_port, local_worker_sessions)
CONTROLS = [
    ("control-1", "018f0000-0000-7000-8000-000000000101", "10.42.0.11", 8080, 7443, 2),
    ("control-2", "018f0000-0000-7000-8000-000000000102", "10.42.0.12", 8081, 7543, 2),
    ("control-3", "018f0000-0000-7000-8000-000000000103", "10.42.0.13", 8082, 7643, 1),
]

WORKERS = [
    ("worker-1", "018f0000-0000-7000-8000-000000000201", "10.42.1.21", 7445, "inference"),
    ("worker-2", "018f0000-0000-7000-8000-000000000202", "10.42.1.22", 7455, "inference"),
    ("worker-3", "018f0000-0000-7000-8000-000000000203", "10.42.1.23", 7465, "inference"),
    ("worker-4", "018f0000-0000-7000-8000-000000000204", "10.42.1.24", 7475, "inference"),
]

RELAY_WORKER = ("relay-1", "018f0000-0000-7000-8000-000000000205", "10.42.1.25", 7485, "relay")

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def kv(key: str, value: object) -> dict:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    if isinstance(value, list):
        return {"key": key, "value": {"arrayValue": {"values": [kv("", v)["value"] for v in value]}}}
    return {"key": key, "value": {"stringValue": str(value)}}


def resource(service_name: str, instance_id: str, host_id: str) -> dict:
    return {
        "attributes": [
            kv("service.name", service_name),
            kv("service.instance.id", instance_id),
            kv("service.version", FDC_VERSION),
            kv("deployment.environment.name", ENV_NAME),
            kv("fdc.cluster.id", CLUSTER_ID),
            kv("fdc.control.group", CONTROL_GROUP),
            kv("host.id", host_id),
            kv("host.arch", "arm64"),
            kv("os.type", "linux"),
        ]
    }


def rand_hex(nbytes: int) -> str:
    return os.urandom(nbytes).hex()


class CumulativeHist:
    """Maintains monotonically increasing OTLP cumulative histogram buckets."""

    def __init__(self, bounds: list[float]) -> None:
        self.bounds = bounds
        self.counts = [0] * (len(bounds) + 1)
        self.total_count = 0
        self.total_sum = 0.0

    def observe(self, value: float) -> None:
        self.total_count += 1
        self.total_sum += value
        for i, b in enumerate(self.bounds):
            if value <= b:
                self.counts[i] += 1
                return
        self.counts[-1] += 1

    def to_dp(self, start_ns: int, now_ns: int, attrs: list[dict]) -> dict:
        return {
            "attributes": attrs,
            "startTimeUnixNano": str(start_ns),
            "timeUnixNano": str(now_ns),
            "count": str(self.total_count),
            "sum": self.total_sum,
            "bucketCounts": [str(c) for c in self.counts],
            "explicitBounds": self.bounds,
        }


def post_json(url: str, payload: dict) -> None:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _NO_PROXY_OPENER.open(req, timeout=5) as resp:
        resp.read()


class ShowcaseState:
    def __init__(self) -> None:
        self.start_ns = time.time_ns()
        self.counters: dict[tuple[str, str, tuple[tuple[str, str], ...]], tuple[dict[str, object], int]] = {}
        self.hists: dict[tuple[str, str, tuple[tuple[str, str], ...]], tuple[dict[str, object], CumulativeHist]] = {}
        self.tick = 0
        self.hosted_seq = 0

    def inc(self, reporter: str, metric: str, attrs: dict[str, object], delta: int = 1) -> int:
        key = (reporter, metric, tuple(sorted((k, str(v)) for k, v in attrs.items())))
        prev = self.counters.get(key, (attrs, 0))[1]
        new_val = prev + delta
        self.counters[key] = (attrs, new_val)
        return new_val

    def obs(self, reporter: str, metric: str, bounds: list[float], attrs: dict[str, object], val: float) -> CumulativeHist:
        key = (reporter, metric, tuple(sorted((k, str(v)) for k, v in attrs.items())))
        entry = self.hists.get(key)
        if entry is None:
            h = CumulativeHist(bounds)
            self.hists[key] = (attrs, h)
        else:
            h = entry[1]
        h.observe(val)
        return h

    def build_and_emit(self, base_url: str, *, include_capture_probe: bool = False) -> None:
        self.tick += 1
        now_ns = time.time_ns()

        c_host, c_id, c_ip, c_http, c_grpc, _local_sess = CONTROLS[(self.tick - 1) % len(CONTROLS)]
        r_host, r_id, _r_ip, _r_port, _ = RELAY_WORKER

        # Mutually exclusive request outcomes so traces, metrics, and logs stay 100% consistent.
        if self.tick % 7 == 0:
            outcome_kind = "overloaded"
        elif self.tick % 4 == 0:
            outcome_kind = "fallback"
        else:
            outcome_kind = "hosted"

        # Rotate entry workers and split-stage pairs independently using hosted_seq
        # (gcd(3, 4) = 1, gcd(5, 4) = 1) so all 4 inference workers (worker-1..4) and
        # all 4 split-stage routes (w1->w2, w2->w3, w3->w4, w4->w1) receive traffic.
        if outcome_kind == "hosted":
            self.hosted_seq += 1
        w1_idx = (self.hosted_seq - 1) % len(WORKERS) if self.hosted_seq > 0 else 0
        w1_host, w1_id, w1_ip, w1_port, _ = WORKERS[w1_idx]
        w2_host, w2_id, w2_ip, w2_port, _ = WORKERS[(w1_idx + 1) % len(WORKERS)]

        model = "qwen3.5-0.8b" if self.tick % 3 != 0 else "qwen3.5-0.8b+coder"
        split_stage = outcome_kind == "hosted" and (self.hosted_seq % 3 != 1)
        do_adapter_load = outcome_kind == "hosted" and (self.hosted_seq % 5 == 0)

        ttft_s = random.uniform(0.035, 0.140)
        itl_s = random.uniform(0.014, 0.038)
        out_tokens = random.randint(24, 96)
        in_tokens = random.randint(32, 220)
        prefix_reused = random.randint(16, 128) if self.tick % 2 == 0 else 0
        dur_s = ttft_s + itl_s * (out_tokens * 0.35)
        dispatch_s = random.uniform(0.002, 0.018)
        forecast_err_s = random.uniform(0.004, 0.030)

        trace_id = rand_hex(16)
        http_span_id = rand_hex(8)
        genai_span_id = rand_hex(8)
        ctrl_rpc_span_id = rand_hex(8)
        wrk1_srv_span_id = rand_hex(8)
        wrk1_sum_span_id = rand_hex(8)
        act_cli_span_id = rand_hex(8)
        act_srv_span_id = rand_hex(8)
        ext_cli_span_id = rand_hex(8)
        ext_srv_span_id = rand_hex(8)
        lora_span_id = rand_hex(8)

        ctrl_spans: list[dict] = []
        resource_spans: list[dict] = []
        resource_logs: list[dict] = []
        ctrl_counters: list[dict] = []
        ctrl_hists: list[dict] = []

        def counter_metric(name: str, unit: str, points: list[tuple[dict[str, object], int]]) -> dict:
            return {
                "name": name,
                "unit": unit,
                "sum": {
                    "dataPoints": [
                        {
                            "attributes": [kv(k, v) for k, v in attrs.items()],
                            "startTimeUnixNano": str(self.start_ns),
                            "timeUnixNano": str(now_ns),
                            "asInt": str(val),
                        }
                        for attrs, val in points
                    ],
                    "aggregationTemporality": 2,
                    "isMonotonic": True,
                },
            }

        def hist_metric(name: str, unit: str, points: list[tuple[dict[str, object], CumulativeHist]]) -> dict:
            return {
                "name": name,
                "unit": unit,
                "histogram": {
                    "dataPoints": [
                        h.to_dp(self.start_ns, now_ns, [kv(k, v) for k, v in attrs.items()])
                        for attrs, h in points
                    ],
                    "aggregationTemporality": 2,
                },
            }

        if outcome_kind == "overloaded":
            t0 = now_ns - int(dispatch_s * 1e9)
            t_end = now_ns
            retry_after_s = 2.0
            ctrl_spans.extend(
                [
                    {
                        "traceId": trace_id,
                        "spanId": http_span_id,
                        "name": "POST /v1/chat/completions",
                        "kind": 2,
                        "startTimeUnixNano": str(t0),
                        "endTimeUnixNano": str(t_end),
                        "attributes": [
                            kv("http.request.method", "POST"),
                            kv("http.route", "/v1/chat/completions"),
                            kv("http.response.status_code", 503),
                            kv("error.type", "MODEL_OVERLOADED"),
                            kv("server.address", c_ip),
                            kv("server.port", c_http),
                            kv("network.protocol.name", "http"),
                            kv("network.transport", "tcp"),
                        ],
                        "status": {"code": 2},
                    },
                    {
                        "traceId": trace_id,
                        "spanId": genai_span_id,
                        "parentSpanId": http_span_id,
                        "name": f"chat {model}",
                        "kind": 2,
                        "startTimeUnixNano": str(t0 + 200_000),
                        "endTimeUnixNano": str(t_end - 100_000),
                        "attributes": [
                            kv("gen_ai.operation.name", "chat"),
                            kv("gen_ai.provider.name", "fdc"),
                            kv("gen_ai.request.model", model),
                            kv("error.type", "MODEL_OVERLOADED"),
                            kv("fdc.dispatch.plan_revision", 3),
                            kv("fdc.dispatch.stage", "primary_pool"),
                            kv("fdc.dispatch.strategy", "min_predicted_ttft"),
                            kv("fdc.dispatch.strategy_revision", 2),
                            kv("fdc.dispatch.pool", "local"),
                            kv("fdc.dispatch.attempts", 1),
                        ],
                        "status": {"code": 2},
                    },
                ]
            )
            dd_attrs = {
                "plan_revision": 3,
                "stage": "primary_pool",
                "strategy": "min_predicted_ttft",
                "strategy_revision": 2,
                "pool": "local",
                "outcome": "overloaded",
                "reason": "no_admittable_group",
            }
            ctrl_counters.append(
                counter_metric(
                    "fdc.request.dispatch.decision",
                    "{request}",
                    [(dd_attrs, self.inc(c_id, "fdc.request.dispatch.decision", dd_attrs, 1))],
                )
            )
            ctrl_hists.append(
                hist_metric(
                    "fdc.request.dispatch.duration",
                    "s",
                    [(
                        {"strategy": "min_predicted_ttft", "outcome": "overloaded", "stage": "primary_pool"},
                        self.obs(
                            c_id,
                            "fdc.request.dispatch.duration",
                            DISPATCH_BUCKETS,
                            {"strategy": "min_predicted_ttft", "outcome": "overloaded", "stage": "primary_pool"},
                            dispatch_s,
                        ),
                    )],
                )
            )
            ctrl_hists.append(
                hist_metric(
                    "fdc.request.dispatch.retry_after",
                    "s",
                    [({}, self.obs(c_id, "fdc.request.dispatch.retry_after", RETRY_AFTER_BUCKETS, {}, retry_after_s))],
                )
            )
            err_srv = {
                "gen_ai.operation.name": "chat",
                "gen_ai.provider.name": "fdc",
                "gen_ai.request.model": model,
                "gen_ai.response.model": model,
                "error.type": "503",
            }
            ctrl_hists.append(
                hist_metric(
                    "gen_ai.server.request.duration",
                    "s",
                    [(err_srv, self.obs(c_id, "gen_ai.server.request.duration", REQUEST_DURATION_BUCKETS, err_srv, dispatch_s))],
                )
            )
            resource_logs.append(
                {
                    "resource": resource("fdc-control", c_id, c_host),
                    "scopeLogs": [
                        {
                            "scope": {"name": "fdc_control::dispatch"},
                            "logRecords": [
                                {
                                    "timeUnixNano": str(t_end),
                                    "severityNumber": 13,
                                    "severityText": "WARN",
                                    "body": {
                                        "stringValue": f"request overloaded model={model} retry_after_s={retry_after_s:.0f} reason=no_admittable_group"
                                    },
                                    "attributes": [
                                        kv("event.name", "fdc.dispatch.overloaded"),
                                        kv("gen_ai.request.model", model),
                                    ],
                                    "traceId": trace_id,
                                    "spanId": genai_span_id,
                                }
                            ],
                        }
                    ],
                }
            )
            resource_spans.append(
                {"resource": resource("fdc-control", c_id, c_host), "scopeSpans": [{"scope": {"name": "fdc-control"}, "spans": ctrl_spans}]}
            )

        elif outcome_kind == "fallback":
            fb_dur_s = random.uniform(0.18, 0.42)
            fb_ttfc_s = random.uniform(0.06, 0.16)
            fb_tpoc_s = random.uniform(0.015, 0.035)
            t0 = now_ns - int((dispatch_s + fb_dur_s) * 1e9)
            t_fb = t0 + int(dispatch_s * 1e9)
            t_end = now_ns
            ctrl_spans.extend(
                [
                    {
                        "traceId": trace_id,
                        "spanId": http_span_id,
                        "name": "POST /v1/chat/completions",
                        "kind": 2,
                        "startTimeUnixNano": str(t0),
                        "endTimeUnixNano": str(t_end),
                        "attributes": [
                            kv("http.request.method", "POST"),
                            kv("http.route", "/v1/chat/completions"),
                            kv("http.response.status_code", 200),
                            kv("server.address", c_ip),
                            kv("server.port", c_http),
                            kv("network.protocol.name", "http"),
                            kv("network.transport", "tcp"),
                        ],
                        "status": {"code": 1},
                    },
                    {
                        "traceId": trace_id,
                        "spanId": genai_span_id,
                        "parentSpanId": http_span_id,
                        "name": f"chat {model}",
                        "kind": 2,
                        "startTimeUnixNano": str(t0 + 400_000),
                        "endTimeUnixNano": str(t_end - 200_000),
                        "attributes": [
                            kv("gen_ai.operation.name", "chat"),
                            kv("gen_ai.provider.name", "fdc"),
                            kv("gen_ai.request.model", model),
                            kv("gen_ai.response.model", "gpt-fallback-sim"),
                            kv("fdc.dispatch.plan_revision", 3),
                            kv("fdc.dispatch.stage", "external_fallback"),
                            kv("fdc.dispatch.strategy", "none"),
                            kv("fdc.dispatch.strategy_revision", 2),
                            kv("fdc.external.provider", "simulated-external"),
                            kv("fdc.external.policy_revision", 1),
                            kv("fdc.external.fallback_cause", "capacity_overflow"),
                        ],
                        "status": {"code": 1},
                    },
                    {
                        "traceId": trace_id,
                        "spanId": ext_cli_span_id,
                        "parentSpanId": genai_span_id,
                        "name": "chat gpt-fallback-sim",
                        "kind": 3,
                        "startTimeUnixNano": str(t_fb),
                        "endTimeUnixNano": str(t_end - 400_000),
                        "attributes": [
                            kv("peer.service", "simulated-external-provider"),
                            kv("service.peer.name", "simulated-external-provider"),
                            kv("server.address", "10.42.9.99"),
                            kv("server.port", 443),
                            kv("network.protocol.name", "http"),
                            kv("network.transport", "tcp"),
                            kv("gen_ai.operation.name", "chat"),
                            kv("gen_ai.provider.name", "simulated-external"),
                            kv("gen_ai.request.model", "gpt-fallback-sim"),
                            kv("gen_ai.response.model", "gpt-fallback-sim"),
                            kv("gen_ai.usage.input_tokens", in_tokens),
                            kv("gen_ai.usage.output_tokens", out_tokens),
                            kv("fdc.external.provider", "simulated-external"),
                            kv("fdc.external.policy_revision", 1),
                            kv("fdc.external.fallback_cause", "capacity_overflow"),
                        ],
                        "status": {"code": 1},
                    },
                ]
            )
            resource_spans.extend(
                [
                    {"resource": resource("fdc-control", c_id, c_host), "scopeSpans": [{"scope": {"name": "fdc-control"}, "spans": ctrl_spans}]},
                    {
                        "resource": resource("simulated-external-provider", "sim-ext-01", "sim-ext"),
                        "scopeSpans": [
                            {
                                "scope": {"name": "simulated-external-provider"},
                                "spans": [
                                    {
                                        "traceId": trace_id,
                                        "spanId": ext_srv_span_id,
                                        "parentSpanId": ext_cli_span_id,
                                        "name": "POST /v1/chat/completions",
                                        "kind": 2,
                                        "startTimeUnixNano": str(t_fb + 1_000_000),
                                        "endTimeUnixNano": str(t_end - 800_000),
                                        "attributes": [
                                            kv("http.request.method", "POST"),
                                            kv("http.route", "/v1/chat/completions"),
                                            kv("http.response.status_code", 200),
                                            kv("server.address", "10.42.9.99"),
                                            kv("server.port", 443),
                                        ],
                                        "status": {"code": 1},
                                    }
                                ],
                            }
                        ],
                    },
                ]
            )
            dd_attrs = {
                "plan_revision": 3,
                "stage": "primary_pool",
                "strategy": "min_predicted_ttft",
                "strategy_revision": 2,
                "pool": "local",
                "outcome": "fell_through",
                "reason": "predicted_ttft_objective_miss",
            }
            ctrl_counters.append(
                counter_metric(
                    "fdc.request.dispatch.decision",
                    "{request}",
                    [(dd_attrs, self.inc(c_id, "fdc.request.dispatch.decision", dd_attrs, 1))],
                )
            )
            cli_base = {
                "gen_ai.operation.name": "chat",
                "gen_ai.provider.name": "simulated-external",
                "gen_ai.request.model": "gpt-fallback-sim",
                "gen_ai.response.model": "gpt-fallback-sim",
            }
            ctrl_hists.extend(
                [
                    hist_metric(
                        "gen_ai.client.operation.duration",
                        "s",
                        [(cli_base, self.obs(c_id, "gen_ai.client.operation.duration", REQUEST_DURATION_BUCKETS, cli_base, fb_dur_s))],
                    ),
                    hist_metric(
                        "gen_ai.client.operation.time_to_first_chunk",
                        "s",
                        [(cli_base, self.obs(c_id, "gen_ai.client.operation.time_to_first_chunk", REQUEST_DURATION_BUCKETS, cli_base, fb_ttfc_s))],
                    ),
                    hist_metric(
                        "gen_ai.client.operation.time_per_output_chunk",
                        "s",
                        [(cli_base, self.obs(c_id, "gen_ai.client.operation.time_per_output_chunk", REQUEST_DURATION_BUCKETS, cli_base, fb_tpoc_s))],
                    ),
                    hist_metric(
                        "gen_ai.client.token.usage",
                        "{token}",
                        [
                            (
                                {**cli_base, "gen_ai.token.type": "input"},
                                self.obs(c_id, "gen_ai.client.token.usage", CLIENT_TOKEN_BUCKETS, {**cli_base, "gen_ai.token.type": "input"}, float(in_tokens)),
                            ),
                            (
                                {**cli_base, "gen_ai.token.type": "output"},
                                self.obs(c_id, "gen_ai.client.token.usage", CLIENT_TOKEN_BUCKETS, {**cli_base, "gen_ai.token.type": "output"}, float(out_tokens)),
                            ),
                        ],
                    ),
                ]
            )
            resource_logs.append(
                {
                    "resource": resource("fdc-control", c_id, c_host),
                    "scopeLogs": [
                        {
                            "scope": {"name": "fdc_control::external"},
                            "logRecords": [
                                {
                                    "timeUnixNano": str(t_fb),
                                    "severityNumber": 9,
                                    "severityText": "INFO",
                                    "body": {
                                        "stringValue": f"routed to simulated external fallback provider=simulated-external in_tokens={in_tokens} out_tokens={out_tokens} dur_ms={fb_dur_s * 1000:.1f}"
                                    },
                                    "attributes": [
                                        kv("event.name", "fdc.external.fallback"),
                                        kv("fdc.external.provider", "simulated-external"),
                                    ],
                                    "traceId": trace_id,
                                    "spanId": ext_cli_span_id,
                                }
                            ],
                        }
                    ],
                }
            )

        else:
            # Hosted inference on FDC workers (single-worker or split-stage across w1 -> w2).
            t0 = now_ns - int(dur_s * 1e9)
            t_dispatch = t0 + int(dispatch_s * 1e9)
            t_end = now_ns
            ctrl_spans.extend(
                [
                    {
                        "traceId": trace_id,
                        "spanId": http_span_id,
                        "name": "POST /v1/chat/completions",
                        "kind": 2,
                        "startTimeUnixNano": str(t0),
                        "endTimeUnixNano": str(t_end),
                        "attributes": [
                            kv("http.request.method", "POST"),
                            kv("http.route", "/v1/chat/completions"),
                            kv("http.response.status_code", 200),
                            kv("server.address", c_ip),
                            kv("server.port", c_http),
                            kv("network.protocol.name", "http"),
                            kv("network.transport", "tcp"),
                        ],
                        "status": {"code": 1},
                    },
                    {
                        "traceId": trace_id,
                        "spanId": genai_span_id,
                        "parentSpanId": http_span_id,
                        "name": f"chat {model}",
                        "kind": 2,
                        "startTimeUnixNano": str(t0 + 500_000),
                        "endTimeUnixNano": str(t_end - 200_000),
                        "attributes": [
                            kv("gen_ai.operation.name", "chat"),
                            kv("gen_ai.provider.name", "fdc"),
                            kv("gen_ai.request.model", model),
                            kv("gen_ai.response.model", model),
                            kv("gen_ai.request.stream", True),
                            kv("gen_ai.usage.input_tokens", in_tokens),
                            kv("gen_ai.usage.output_tokens", out_tokens),
                            kv("gen_ai.usage.cache_read.input_tokens", prefix_reused),
                            kv("gen_ai.response.finish_reasons", ["stop"]),
                            kv("gen_ai.response.time_to_first_chunk", round(ttft_s, 4)),
                            kv("fdc.server.max_inter_token_latency", round(itl_s * 1.4, 4)),
                            kv("fdc.dispatch.plan_revision", 3),
                            kv("fdc.dispatch.stage", "primary_pool"),
                            kv("fdc.dispatch.strategy", "min_predicted_ttft"),
                            kv("fdc.dispatch.strategy_revision", 2),
                            kv("fdc.dispatch.pool", "local"),
                            kv("fdc.dispatch.execution_group", f"grp-{(self.tick % 2) + 1}"),
                            kv("fdc.dispatch.selection_path", "split_stage" if split_stage else "single_worker"),
                            kv("fdc.dispatch.pd_mode", "unified"),
                            kv("fdc.dispatch.predicted_ttft", round(max(0.01, ttft_s - forecast_err_s), 4)),
                            kv("fdc.dispatch.attempts", 1),
                        ],
                        "status": {"code": 1},
                    },
                    {
                        "traceId": trace_id,
                        "spanId": ctrl_rpc_span_id,
                        "parentSpanId": genai_span_id,
                        "name": "fdc.v1.Inference/Run",
                        "kind": 3,
                        "startTimeUnixNano": str(t_dispatch),
                        "endTimeUnixNano": str(t_end - 500_000),
                        "attributes": [
                            kv("peer.service", "fdc-worker"),
                            kv("service.peer.name", "fdc-worker"),
                            kv("server.address", w1_ip),
                            kv("server.port", w1_port),
                            kv("network.transport", "quic"),
                            kv("network.protocol.name", "quic"),
                            kv("rpc.system.name", "grpc"),
                            kv("rpc.system", "grpc"),
                            kv("rpc.service", "fdc.v1.Inference"),
                            kv("rpc.method", "Run"),
                            kv("rpc.status_code", 0),
                            kv("rpc.grpc.status_code", 0),
                        ],
                        "status": {"code": 1},
                    },
                ]
            )
            wrk1_spans = [
                {
                    "traceId": trace_id,
                    "spanId": wrk1_srv_span_id,
                    "parentSpanId": ctrl_rpc_span_id,
                    "name": "fdc.inference.request",
                    "kind": 2,
                    "startTimeUnixNano": str(t_dispatch + 400_000),
                    "endTimeUnixNano": str(t_end - 800_000),
                    "attributes": [
                        kv("server.address", w1_ip),
                        kv("server.port", w1_port),
                        kv("network.transport", "quic"),
                        kv("network.protocol.name", "quic"),
                        kv("rpc.system.name", "grpc"),
                        kv("rpc.system", "grpc"),
                        kv("rpc.service", "fdc.v1.Inference"),
                        kv("rpc.method", "Run"),
                        kv("rpc.status_code", 0),
                    ],
                    "status": {"code": 1},
                },
                {
                    "traceId": trace_id,
                    "spanId": wrk1_sum_span_id,
                    "parentSpanId": wrk1_srv_span_id,
                    "name": "fdc.worker.execution_summary",
                    "kind": 1,
                    "startTimeUnixNano": str(t_dispatch + 800_000),
                    "endTimeUnixNano": str(t_end - 1_000_000),
                    "attributes": [
                        kv("stage", 0),
                        kv("partial", split_stage),
                        kv("sequences", 2),
                        kv("prefix_reuse_tokens", prefix_reused),
                        kv("prefix_copy_calls", 1 if prefix_reused else 0),
                        kv("elapsed_fairness_picks", 1),
                        kv("output_preemptions", 1 if self.tick % 6 == 0 else 0),
                        kv("short_prefill_yields", 1 if self.tick % 3 == 0 else 0),
                        kv("sparse_penalty_steps", 0),
                        kv("subfloor_chunks_used", 1),
                    ],
                    "status": {"code": 1},
                },
            ]
            if do_adapter_load:
                wrk1_spans.append(
                    {
                        "traceId": trace_id,
                        "spanId": lora_span_id,
                        "parentSpanId": wrk1_srv_span_id,
                        "name": "fdc.adapter.load",
                        "kind": 1,
                        "startTimeUnixNano": str(t_dispatch + 500_000),
                        "endTimeUnixNano": str(t_dispatch + 12_000_000),
                        "attributes": [kv("detached", True), kv("outcome", "loaded")],
                        "status": {"code": 1},
                    }
                )
            if split_stage:
                act_start = t_dispatch + int(ttft_s * 0.4 * 1e9)
                act_end = t_end - 1_200_000
                wrk1_spans.append(
                    {
                        "traceId": trace_id,
                        "spanId": act_cli_span_id,
                        "parentSpanId": wrk1_srv_span_id,
                        "name": "fdc.inference.activation",
                        "kind": 3,
                        "startTimeUnixNano": str(act_start),
                        "endTimeUnixNano": str(act_end),
                        "attributes": [
                            kv("peer.service", "fdc-worker"),
                            kv("service.peer.name", "fdc-worker"),
                            kv("server.address", w2_ip),
                            kv("server.port", w2_port),
                            kv("network.transport", "quic"),
                            kv("network.protocol.name", "quic"),
                        ],
                        "status": {"code": 1},
                    }
                )
                resource_spans.append(
                    {
                        "resource": resource("fdc-worker", w2_id, w2_host),
                        "scopeSpans": [
                            {
                                "scope": {"name": "fdc-worker"},
                                "spans": [
                                    {
                                        "traceId": trace_id,
                                        "spanId": act_srv_span_id,
                                        "parentSpanId": act_cli_span_id,
                                        "name": "fdc.inference.activation",
                                        "kind": 2,
                                        "startTimeUnixNano": str(act_start + 300_000),
                                        "endTimeUnixNano": str(act_end - 300_000),
                                        "attributes": [
                                            kv("server.address", w2_ip),
                                            kv("server.port", w2_port),
                                            kv("network.transport", "quic"),
                                            kv("network.protocol.name", "quic"),
                                            kv("stage", 1),
                                            kv("partial", True),
                                        ],
                                        "status": {"code": 1},
                                    }
                                ],
                            }
                        ],
                    }
                )
            resource_spans.extend(
                [
                    {"resource": resource("fdc-control", c_id, c_host), "scopeSpans": [{"scope": {"name": "fdc-control"}, "spans": ctrl_spans}]},
                    {"resource": resource("fdc-worker", w1_id, w1_host), "scopeSpans": [{"scope": {"name": "fdc-worker"}, "spans": wrk1_spans}]},
                ]
            )

            cc_attrs = {"outcome": "reused" if self.tick % 2 == 0 else "opened"}
            pd_attrs = {"lane": "start" if self.tick % 2 == 0 else "settlement", "outcome": "waited"}
            dd_attrs = {
                "plan_revision": 3,
                "stage": "primary_pool",
                "strategy": "min_predicted_ttft",
                "strategy_revision": 2,
                "pool": "local",
                "outcome": "selected",
                "reason": "selected",
            }
            ctrl_counters.extend(
                [
                    counter_metric("fdc.network.class_connection", "{prompt}", [(cc_attrs, self.inc(c_id, "fdc.network.class_connection", cc_attrs, 1))]),
                    counter_metric("fdc.control.peer.decode", "{call}", [(pd_attrs, self.inc(c_id, "fdc.control.peer.decode", pd_attrs, 1))]),
                    counter_metric("fdc.request.dispatch.decision", "{request}", [(dd_attrs, self.inc(c_id, "fdc.request.dispatch.decision", dd_attrs, 1))]),
                ]
            )
            srv_base = {
                "gen_ai.operation.name": "chat",
                "gen_ai.provider.name": "fdc",
                "gen_ai.request.model": model,
                "gen_ai.response.model": model,
            }
            ferr_attrs = {"dimension": "ttft_later" if self.tick % 2 == 0 else "ttft_sooner"}
            ctrl_hists.extend(
                [
                    hist_metric(
                        "fdc.request.dispatch.duration",
                        "s",
                        [(
                            {"strategy": "min_predicted_ttft", "outcome": "selected", "stage": "primary_pool"},
                            self.obs(c_id, "fdc.request.dispatch.duration", DISPATCH_BUCKETS, {"strategy": "min_predicted_ttft", "outcome": "selected", "stage": "primary_pool"}, dispatch_s),
                        )],
                    ),
                    hist_metric(
                        "fdc.scheduler.forecast.error",
                        "s",
                        [(ferr_attrs, self.obs(c_id, "fdc.scheduler.forecast.error", DISPATCH_BUCKETS, ferr_attrs, forecast_err_s))],
                    ),
                    hist_metric("gen_ai.server.request.duration", "s", [(srv_base, self.obs(c_id, "gen_ai.server.request.duration", REQUEST_DURATION_BUCKETS, srv_base, dur_s))]),
                    hist_metric("fdc.server.inter_token_latency", "s", [(srv_base, self.obs(c_id, "fdc.server.inter_token_latency", PER_OUTPUT_TOKEN_BUCKETS, srv_base, itl_s))]),
                    hist_metric("gen_ai.server.time_per_output_token", "s", [(srv_base, self.obs(c_id, "gen_ai.server.time_per_output_token", PER_OUTPUT_TOKEN_BUCKETS, srv_base, itl_s * 0.92))]),
                    hist_metric("gen_ai.server.time_to_first_token", "s", [(srv_base, self.obs(c_id, "gen_ai.server.time_to_first_token", FIRST_TOKEN_BUCKETS, srv_base, ttft_s))]),
                ]
            )
            resource_logs.extend(
                [
                    {
                        "resource": resource("fdc-control", c_id, c_host),
                        "scopeLogs": [
                            {
                                "scope": {"name": "fdc_control::dispatch"},
                                "logRecords": [
                                    {
                                        "timeUnixNano": str(t_dispatch),
                                        "severityNumber": 9,
                                        "severityText": "INFO",
                                        "body": {
                                            "stringValue": f"request dispatched model={model} stage=primary_pool strategy=min_predicted_ttft split={str(split_stage).lower()} ttft_ms={ttft_s * 1000:.1f} out_tokens={out_tokens}"
                                        },
                                        "attributes": [kv("event.name", "fdc.dispatch.selected"), kv("gen_ai.request.model", model)],
                                        "traceId": trace_id,
                                        "spanId": genai_span_id,
                                    }
                                ],
                            }
                        ],
                    },
                    {
                        "resource": resource("fdc-worker", w1_id, w1_host),
                        "scopeLogs": [
                            {
                                "scope": {"name": "fdc_worker::execution"},
                                "logRecords": [
                                    {
                                        "timeUnixNano": str(t_end - 800_000),
                                        "severityNumber": 9,
                                        "severityText": "INFO",
                                        "body": {
                                            "stringValue": f"stage completed worker={w1_host} partial={str(split_stage).lower()} prefix_reuse_tokens={prefix_reused} itl_ms={itl_s * 1000:.1f}"
                                        },
                                        "attributes": [kv("event.name", "fdc.worker.stage_completed"), kv("prefix_reuse_tokens", prefix_reused)],
                                        "traceId": trace_id,
                                        "spanId": wrk1_srv_span_id,
                                    }
                                ],
                            }
                        ],
                    },
                ]
            )

        # Keep relay-role worker visible via periodic ControlSession heartbeat.
        if self.tick % 3 == 0:
            hb_trace = rand_hex(16)
            hb_cli = rand_hex(8)
            hb_srv = rand_hex(8)
            resource_spans.append(
                {
                    "resource": resource("fdc-worker", r_id, r_host),
                    "scopeSpans": [
                        {
                            "scope": {"name": "fdc-worker"},
                            "spans": [
                                {
                                    "traceId": hb_trace,
                                    "spanId": hb_cli,
                                    "name": "fdc.v1.ControlSession/Heartbeat",
                                    "kind": 3,
                                    "startTimeUnixNano": str(now_ns - 6_000_000),
                                    "endTimeUnixNano": str(now_ns - 1_000_000),
                                    "attributes": [
                                        kv("peer.service", "fdc-control"),
                                        kv("service.peer.name", "fdc-control"),
                                        kv("server.address", c_ip),
                                        kv("server.port", c_grpc),
                                        kv("rpc.system.name", "grpc"),
                                        kv("rpc.service", "fdc.v1.ControlSession"),
                                        kv("rpc.method", "Heartbeat"),
                                    ],
                                    "status": {"code": 1},
                                }
                            ],
                        }
                    ],
                }
            )
            ctrl_spans.append(
                {
                    "traceId": hb_trace,
                    "spanId": hb_srv,
                    "parentSpanId": hb_cli,
                    "name": "fdc.v1.ControlSession/Heartbeat",
                    "kind": 2,
                    "startTimeUnixNano": str(now_ns - 5_500_000),
                    "endTimeUnixNano": str(now_ns - 1_500_000),
                    "attributes": [
                        kv("server.address", c_ip),
                        kv("server.port", c_grpc),
                        kv("rpc.system.name", "grpc"),
                        kv("rpc.service", "fdc.v1.ControlSession"),
                        kv("rpc.method", "Heartbeat"),
                    ],
                    "status": {"code": 1},
                }
            )

        post_json(f"{base_url}/v1/traces", {"resourceSpans": resource_spans})

        # --- Emit coherent process-local and fleet-wide gauges for ALL 3 controls ---
        def gauge(name: str, unit: str, points: list[tuple[dict[str, object], int | float]]) -> dict:
            dps = []
            for attrs, val in points:
                dp: dict = {
                    "attributes": [kv(k, v) for k, v in attrs.items()],
                    "timeUnixNano": str(now_ns),
                }
                if isinstance(val, int):
                    dp["asInt"] = str(val)
                else:
                    dp["asDouble"] = float(val)
                dps.append(dp)
            return {"name": name, "unit": unit, "gauge": {"dataPoints": dps}}

        llm_text_state = "enabled" if include_capture_probe else "disabled"
        resource_metrics: list[dict] = []
        for idx, (host, cid, _ip, _hp, _gp, local_sessions) in enumerate(CONTROLS):
            gauges = [
                # Process-local gauges: each control reports 1 serving node and its own worker sessions
                # so `sum(fdc_control_nodes)` == 3 and `sum(fdc_control_worker_sessions)` == 5.
                gauge("fdc.control.nodes", "{node}", [({"group": CONTROL_GROUP, "state": "serving"}, 1)]),
                gauge(
                    "fdc.control.dispatch_catalog.bytes",
                    "By",
                    [
                        ({"group": CONTROL_GROUP, "state": "used"}, 142_000 + ((self.tick + idx) % 5) * 2048),
                        ({"group": CONTROL_GROUP, "state": "limit"}, 1_048_576),
                    ],
                ),
                gauge("fdc.control.dispatch_catalog.deferred_groups", "{group}", [({"group": CONTROL_GROUP}, 0)]),
                gauge("fdc.control.worker_sessions", "{session}", [({"group": CONTROL_GROUP}, local_sessions)]),
                # Replicated fleet-wide observations (aggregated by `max`/`min` in dashboards)
                gauge("fdc.control.discovered", "{node}", [({}, 3)]),
                gauge("fdc.control.reachable", "{node}", [({}, 3)]),
                gauge("fdc.control.serving", "{node}", [({}, 3)]),
                gauge("fdc.control.draining", "{node}", [({}, 0)]),
                gauge("fdc.control.preferred", "{node}", [({}, 2)]),
                gauge("fdc.control.fallback_eligible", "{node}", [({}, 1)]),
                gauge("fdc.control.active_worker_sessions", "{session}", [({}, 5)]),
                gauge("fdc.etcd.members", "{node}", [({}, 3)]),
                gauge("fdc.etcd.voters", "{node}", [({}, 3)]),
                gauge("fdc.etcd.healthy_voters", "{node}", [({}, 3)]),
                gauge("fdc.etcd.quorum_available", "1", [({}, 1)]),
                gauge("fdc.etcd.failure_tolerance", "{node}", [({}, 1)]),
                gauge(
                    "fdc.model.execution_groups",
                    "{group}",
                    [
                        ({"state": "ready"}, 3),
                        ({"state": "preparing"}, 1 if do_adapter_load else 0),
                        ({"state": "retiring"}, 0),
                        ({"state": "failed"}, 0),
                    ],
                ),
                gauge("fdc.network.quic.connections", "{connection}", [({"state": "ready"}, 8)]),
                gauge(
                    "fdc.telemetry.configuration",
                    "1",
                    [
                        ({"signal": "metrics", "state": "enabled"}, 1),
                        ({"signal": "traces", "state": "enabled"}, 1),
                        ({"signal": "logs", "state": "enabled"}, 1),
                        ({"signal": "llm_text", "state": llm_text_state}, 1),
                        ({"signal": "trace_destinations", "state": "disabled"}, 1),
                    ],
                ),
                gauge("fdc.telemetry.worker_refusals", "{worker}", [({"refusal": "capture_disabled_requires_tls"}, 0)]),
            ]
            m_list = gauges
            if cid == c_id:
                m_list = gauges + ctrl_counters + ctrl_hists
            resource_metrics.append(
                {
                    "resource": resource("fdc-control", cid, host),
                    "scopeMetrics": [{"scope": {"name": "fdc-observability"}, "metrics": m_list}],
                }
            )

        post_json(f"{base_url}/v1/metrics", {"resourceMetrics": resource_metrics})
        post_json(f"{base_url}/v1/logs", {"resourceLogs": resource_logs})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://otel-collector:4318", help="OTLP/HTTP base URL")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between emitted batches")
    parser.add_argument("--count", type=int, default=0, help="Number of batches (0 = run continuously)")
    parser.add_argument("--capture-probe", action="store_true", help="Emit llm_text=enabled gauge state (no content) to test capture alert")
    args = parser.parse_args()

    stop = False

    def handle_signal(_sig: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    base = args.endpoint.rstrip("/")
    state = ShowcaseState()
    print(f"fdc-showcase-demo: emitting coherent 34-metric + full-trace + log showcase to {base}")
    sys.stdout.flush()

    emitted = 0
    while not stop:
        try:
            state.build_and_emit(base, include_capture_probe=args.capture_probe)
            emitted += 1
            if emitted == 1 or emitted % 10 == 0:
                print(f"fdc-showcase-demo: emitted batch #{emitted}")
                sys.stdout.flush()
            if args.count and emitted >= args.count:
                return 0
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            print(f"fdc-showcase-demo: waiting for collector at {base} ({err})", file=sys.stderr)
            sys.stderr.flush()
        time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
