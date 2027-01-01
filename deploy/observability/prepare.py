#!/usr/bin/env python3
"""Prepare private runtime state, stack-specific OTel Collector config,
and ephemeral loopback credentials for the FDC observability showcase.

Stdlib Python 3 only (no pip/uv/Rust dependencies).
"""

from __future__ import annotations

import argparse
import hashlib
import http.cookiejar
import json
import os
import pathlib
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

BUNDLE_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = BUNDLE_DIR.parent.parent
UI_IMAGE = "docker.io/apache/skywalking-ui:horizon-1.1.0@sha256:9ff809469aa1343ce35a016079e18524ea62c580b8c1e2d719b1505e54b8c35e"
GRAFANA_IMAGE = "docker.io/grafana/grafana:12.1.0@sha256:6ac590e7cabc2fbe8d7b8fc1ce9c9f0582177b334e0df9c927ebd9670469440f"

# Explicit, content-free metadata allowlist enforced before every trace backend.
ALLOWED_RESOURCE_ATTRS = [
    "service.name",
    "service.instance.id",
    "service.instance",
    "service.version",
    "service.layer",
    "deployment.environment.name",
    "host.id",
    "host.arch",
    "os.type",
    "fdc.cluster.id",
    "fdc.control.group",
    "fdc.service.role",
]

ALLOWED_SPAN_ATTRS = [
    "http.request.method",
    "http.route",
    "http.response.status_code",
    "peer.service",
    "service.peer.name",
    "server.address",
    "server.port",
    "network.transport",
    "network.protocol.name",
    "rpc.system.name",
    "rpc.system",
    "rpc.service",
    "rpc.method",
    "rpc.status_code",
    "rpc.grpc.status_code",
    "error.type",
    "gen_ai.operation.name",
    "gen_ai.provider.name",
    "gen_ai.request.model",
    "gen_ai.request.stream",
    "gen_ai.request.max_tokens",
    "gen_ai.request.temperature",
    "gen_ai.request.top_p",
    "gen_ai.request.seed",
    "gen_ai.response.model",
    "gen_ai.response.id",
    "gen_ai.response.finish_reasons",
    "gen_ai.response.time_to_first_chunk",
    "fdc.server.max_inter_token_latency",
    "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens",
    "gen_ai.usage.cache_read.input_tokens",
    "gen_ai.usage.reasoning.output_tokens",
    "fdc.dispatch.plan_revision",
    "fdc.dispatch.stage",
    "fdc.dispatch.strategy",
    "fdc.dispatch.strategy_revision",
    "fdc.dispatch.pool",
    "fdc.dispatch.execution_group",
    "fdc.dispatch.fallthroughs",
    "fdc.dispatch.selection_path",
    "fdc.dispatch.pd_mode",
    "fdc.dispatch.predicted_ttft",
    "fdc.dispatch.attempts",
    "fdc.external.provider",
    "fdc.external.policy_revision",
    "fdc.external.fallback_cause",
    "fdc.content.omitted",
    "sparse_penalty_steps",
    "subfloor_chunks_used",
    "short_prefill_yields",
    "prefix_reuse_tokens",
    "prefix_copy_calls",
    "elapsed_fairness_picks",
    "output_preemptions",
    "detached",
    "outcome",
    "stage",
    "partial",
    "sequences",
]


def detect_container_engine() -> str:
    """Prefer explicit FDC_CONTAINER_ENGINE, else podman when reachable, else docker."""
    explicit = os.environ.get("FDC_CONTAINER_ENGINE", "").strip().lower()
    if explicit in ("docker", "podman"):
        return explicit
    for candidate in ("podman", "docker"):
        if shutil.which(candidate):
            rc = subprocess.run(
                [candidate, "info"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
            if rc == 0:
                return candidate
    for candidate in ("docker", "podman"):
        if shutil.which(candidate):
            return candidate
    raise SystemExit("neither docker nor podman was found on PATH")


# On macOS, /var, /tmp, and /etc are OS-level symlinks into /private/*.
_DARWIN_SYSTEM_SYMLINKS = {"/var", "/tmp", "/etc"}


def validate_state_dir(raw_path: pathlib.Path) -> pathlib.Path:
    """Lexically normalize state_dir WITHOUT resolving symlinks and refuse any symlinked component."""
    abs_path = pathlib.Path(os.path.abspath(os.fspath(raw_path)))
    # Walk every ancestor + the target itself from root downward without following symlinks.
    current = pathlib.Path(abs_path.anchor)
    for part in abs_path.parts[1:]:
        current = current / part
        if os.path.lexists(current) and current.is_symlink():
            if sys.platform == "darwin" and str(current) in _DARWIN_SYSTEM_SYMLINKS:
                continue
            raise SystemExit(f"refusing symlinked state directory component: {current}")
    return abs_path


def ensure_owned_dir(path: pathlib.Path, mode: int, *, allow_create_parent: bool = False) -> None:
    """Create a showcase-owned directory with explicit permissions and refuse symlinks.

    Never chmods pre-existing ancestor directories outside the showcase state root.
    """
    if os.path.lexists(path) and path.is_symlink():
        raise SystemExit(f"refusing symlinked state directory: {path}")
    if allow_create_parent and not os.path.lexists(path.parent):
        # Only create missing immediate parent (e.g. `.fdc-observability`) with 0755;
        # never modify permissions of pre-existing parents.
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.parent.is_symlink():
            raise SystemExit(f"refusing symlinked state parent directory: {path.parent}")
        os.chmod(path.parent, 0o755)
    elif os.path.lexists(path.parent) and path.parent.is_symlink():
        raise SystemExit(f"refusing symlinked state parent directory: {path.parent}")

    path.mkdir(exist_ok=True)
    if path.is_symlink():
        raise SystemExit(f"refusing symlinked state directory: {path}")
    os.chmod(path, mode)
    st = os.lstat(path)
    if not stat.S_ISDIR(st.st_mode):
        raise SystemExit(f"state path is not a directory: {path}")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"refusing redirect to {newurl}", headers, fp)


HORIZON_LOOPBACK_ORIGIN = "http://127.0.0.1:8090"


def atomic_write_private(path: pathlib.Path, content: str, mode: int = 0o600) -> None:
    """Write a file atomically with strict permissions and symlink refusal."""
    if path.is_symlink():
        raise SystemExit(f"refusing to write through symlink: {path}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    tmp_path = pathlib.Path(tmp_name)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        tmp_path.replace(path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def resolve_canonical(rel_in_obs: str, filename_in_canonical: str) -> pathlib.Path:
    """Resolve canonical FDC observability files in either `fdc` or synced `fdc-cli`."""
    candidates = [
        BUNDLE_DIR / "canonical" / filename_in_canonical,
        REPO_ROOT / "observability" / rel_in_obs,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit(
        f"missing canonical observability asset {filename_in_canonical} "
        f"(checked {', '.join(str(c) for c in candidates)})"
    )


def render_collector_config(*, stack: str, node_cubes: bool) -> str:
    """Render a stack-specific OTel Collector config with zero dead exporters."""
    enable_sky = stack in ("skywalking", "all")
    enable_graf = stack in ("grafana", "all")

    res_list = json.dumps(ALLOWED_RESOURCE_ATTRS)
    span_list = json.dumps(ALLOWED_SPAN_ATTRS)

    sky_cube_res_stmts: list[str] = []
    sky_cube_span_stmts: list[str] = []
    if node_cubes:
        # Run strictly in `context: resource` with an idempotency guard so
        # multi-span / multi-metric batches mutate `service.name` exactly once.
        # Compose `<service>@<host.id>` so co-located control + worker on one host
        # never collapse into one cube. On internal CLIENT hops that carry
        # server.address, clear generic internal peer overrides so SkyWalking 11.1
        # TAL learns exact per-worker address aliases.
        sky_cube_res_stmts = [
            '          - \'set(attributes["fdc.service.role"], attributes["service.name"]) where attributes["service.name"] != nil and attributes["fdc.service.role"] == nil\'',
            '          - \'set(attributes["service.name"], Concat([attributes["fdc.service.role"], "@", attributes["host.id"]], "")) where attributes["host.id"] != nil and attributes["fdc.service.role"] != nil\'',
        ]
        sky_cube_span_stmts = [
            '          - \'delete_key(attributes, "peer.service") where kind == SPAN_KIND_CLIENT and attributes["server.address"] != nil and (attributes["peer.service"] == "fdc-worker" or attributes["peer.service"] == "fdc-control")\'',
            '          - \'delete_key(attributes, "service.peer.name") where kind == SPAN_KIND_CLIENT and attributes["server.address"] != nil and (attributes["service.peer.name"] == "fdc-worker" or attributes["service.peer.name"] == "fdc-control")\'',
        ]

    lines = [
        "# Generated by deploy/observability/prepare.py (local loopback showcase).",
        f"# Active stack: {stack} | SkyWalking per-node 3D cubes: {str(node_cubes).lower()}",
        "receivers:",
        "  otlp:",
        "    protocols:",
        "      grpc:",
        "        endpoint: 0.0.0.0:4317",
        "      http:",
        "        endpoint: 0.0.0.0:4318",
        "",
        "processors:",
        "  memory_limiter:",
        "    check_interval: 1s",
        "    limit_mib: 256",
        "    spike_limit_mib: 64",
        "  filter/no_events:",
        "    error_mode: propagate",
        "    trace_conditions:",
        "      - 'spanevent.name != nil'",
        "  transform/metadata:",
        "    error_mode: propagate",
        "    trace_statements:",
        "      - context: resource",
        "        statements:",
        f"          - 'keep_keys(attributes, {res_list})'",
        "      - context: scope",
        "        statements:",
        '          - \'delete_matching_keys(attributes, ".*")\'',
        "      - context: span",
        "        statements:",
        '          - \'set(status.message, "")\'',
        f"          - 'keep_keys(attributes, {span_list})'",
        "  batch:",
        "    send_batch_size: 256",
        "    send_batch_max_size: 512",
        "    timeout: 2s",
    ]

    if enable_graf:
        # Clear unit "1" on the two unitless gauges whose canonical dashboard & alert
        # queries expect unsuffixed names (Prometheus translator 0.167+ appends _ratio).
        lines += [
            "  transform/prometheus_units:",
            "    error_mode: propagate",
            "    metric_statements:",
            "      - context: metric",
            "        statements:",
            '          - \'set(unit, "") where name == "fdc.telemetry.configuration" or name == "fdc.etcd.quorum_available"\'',
        ]

    if enable_sky:
        lines += [
            "  resource/skywalking:",
            "    attributes:",
            "      - key: service.layer",
            "        action: upsert",
            "        value: OTLP_GENERAL",
            "  transform/skywalking_traces:",
            "    error_mode: propagate",
            "    trace_statements:",
            "      - context: resource",
            "        statements:",
            *(sky_cube_res_stmts or ['          - \'set(attributes["service.layer"], "OTLP_GENERAL")\'']),
        ]
        if sky_cube_span_stmts:
            lines += [
                "      - context: span",
                "        statements:",
                *sky_cube_span_stmts,
            ]
        lines += [
            "  transform/skywalking_metrics:",
            "    error_mode: propagate",
            "    metric_statements:",
        ]
        if sky_cube_res_stmts:
            lines += [
                "      - context: resource",
                "        statements:",
                *sky_cube_res_stmts,
            ]
        lines += [
            "      - context: metric",
            "        statements:",
            '          - \'replace_pattern(name, "[.]", "_") where IsMatch(name, "^(gen_ai|fdc)[.]")\'',
            "  transform/skywalking_logs:",
            "    error_mode: propagate",
            "    log_statements:",
            "      - context: resource",
            "        statements:",
            *sky_cube_res_stmts,
            '          - \'set(attributes["service.instance"], attributes["service.instance.id"]) where attributes["service.instance.id"] != nil\'',
        ]

    lines += ["", "exporters:"]
    if enable_sky:
        lines += [
            "  otlp_grpc/skywalking:",
            "    endpoint: skywalking-oap:11800",
            "    tls:",
            "      insecure: true",
            "    sending_queue: { enabled: true, num_consumers: 2, queue_size: 2048 }",
            "    retry_on_failure: { enabled: true, initial_interval: 1s, max_interval: 5s, max_elapsed_time: 30s }",
        ]
    if enable_graf:
        lines += [
            "  prometheus:",
            "    endpoint: 0.0.0.0:8889",
            "    enable_open_metrics: true",
            "    translation_strategy: UnderscoreEscapingWithSuffixes",
            "    resource_constant_labels:",
            "      included:",
            "        - fdc.cluster.id",
            "        - deployment.environment.name",
            "        - fdc.control.group",
            "  otlp_grpc/tempo:",
            "    endpoint: tempo:4317",
            "    tls:",
            "      insecure: true",
            "    sending_queue: { enabled: true, num_consumers: 2, queue_size: 2048 }",
            "    retry_on_failure: { enabled: true, initial_interval: 1s, max_interval: 5s, max_elapsed_time: 30s }",
            "  otlp_http/loki:",
            "    endpoint: http://loki:3100/otlp",
            "    sending_queue: { enabled: true, num_consumers: 2, queue_size: 2048 }",
            "    retry_on_failure: { enabled: true, initial_interval: 1s, max_interval: 5s, max_elapsed_time: 30s }",
        ]

    lines += ["", "service:", "  pipelines:"]
    if enable_sky:
        lines += [
            "    traces/skywalking:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, filter/no_events, transform/metadata, resource/skywalking, transform/skywalking_traces, batch]",
            "      exporters: [otlp_grpc/skywalking]",
            "    metrics/skywalking:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, resource/skywalking, transform/skywalking_metrics, batch]",
            "      exporters: [otlp_grpc/skywalking]",
            "    logs/skywalking:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, resource/skywalking, transform/skywalking_logs, batch]",
            "      exporters: [otlp_grpc/skywalking]",
        ]
    if enable_graf:
        lines += [
            "    traces/grafana:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, filter/no_events, transform/metadata, batch]",
            "      exporters: [otlp_grpc/tempo]",
            "    metrics/grafana:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, transform/prometheus_units, batch]",
            "      exporters: [prometheus]",
            "    logs/grafana:",
            "      receivers: [otlp]",
            "      processors: [memory_limiter, batch]",
            "      exporters: [otlp_http/loki]",
        ]

    return "\n".join(lines) + "\n"


def hash_horizon_password(engine: str, password: str) -> str:
    """Hash the local Horizon UI password via Argon2id inside the pinned UI container."""
    script = (
        'const fs = require("fs"), argon2 = require("argon2");'
        'const pw = fs.readFileSync(0, "utf8");'
        'argon2.hash(pw, { type: argon2.argon2id }).then((h) => process.stdout.write(h));'
    )
    proc = subprocess.run(
        [engine, "run", "--rm", "-i", "--entrypoint", "node", UI_IMAGE, "-e", script],
        input=password.encode("utf-8"),
        capture_output=True,
        check=True,
    )
    digest = proc.stdout.decode("utf-8").strip()
    if not digest.startswith("$argon2id$"):
        raise SystemExit("failed to generate valid Argon2id hash for Horizon UI")
    return digest


def reset_grafana_persisted_password(engine: str, project_name: str, password: str) -> None:
    """Update persisted Grafana SQLite admin password if a volume already has grafana.db."""
    container_name = f"{project_name}-grafana-1"
    vol_name = f"{project_name}_grafana-data"
    running_proc = subprocess.run(
        [engine, "inspect", "-f", "{{.State.Running}}", container_name],
        capture_output=True,
        text=True,
    )
    if running_proc.returncode == 0 and running_proc.stdout.strip() == "true":
        subprocess.run(
            [
                engine,
                "exec",
                "-i",
                container_name,
                "grafana",
                "cli",
                "admin",
                "reset-admin-password",
                "--password-from-stdin",
            ],
            input=(password + "\n").encode("utf-8"),
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return

    vol_proc = subprocess.run(
        [engine, "volume", "inspect", vol_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if vol_proc.returncode != 0:
        return  # Fresh volume initializes admin password from GF_SECURITY_ADMIN_PASSWORD on first boot.

    script = (
        'if [ -f /var/lib/grafana/grafana.db ]; then '
        'grafana cli --homepath /usr/share/grafana admin reset-admin-password --password-from-stdin; '
        'fi'
    )
    subprocess.run(
        [
            engine,
            "run",
            "--rm",
            "-i",
            "-v",
            f"{vol_name}:/var/lib/grafana",
            "--entrypoint",
            "/bin/sh",
            GRAFANA_IMAGE,
            "-c",
            script,
        ],
        input=(password + "\n").encode("utf-8"),
        check=True,
        stdout=subprocess.DEVNULL,
    )


def _read_horizon_env_state(path: pathlib.Path) -> str:
    """Classify secrets/horizon.env as missing | placeholder | configured | corrupt."""
    if not os.path.lexists(path):
        return "missing"
    if path.is_symlink():
        raise SystemExit(f"refusing symlinked secret file: {path}")
    raw = path.read_text(encoding="utf-8")
    m = re.search(r"^HORIZON_AUTH_LOCAL_USERS='([^']*)'\s*$", raw, re.MULTILINE)
    if not m:
        return "corrupt"
    try:
        users = json.loads(m.group(1))
    except json.JSONDecodeError:
        return "corrupt"
    if not isinstance(users, list):
        return "corrupt"
    if len(users) == 0:
        return "placeholder"
    for entry in users:
        if (
            isinstance(entry, dict)
            and entry.get("username") == "admin"
            and isinstance(entry.get("passwordHash"), str)
            and entry["passwordHash"].startswith("$argon2id$")
        ):
            return "configured"
    return "corrupt"


def _read_grafana_env_state(path: pathlib.Path) -> tuple[str, str | None]:
    """Classify secrets/grafana.env as (missing|placeholder|configured|corrupt, password)."""
    if not os.path.lexists(path):
        return "missing", None
    if path.is_symlink():
        raise SystemExit(f"refusing symlinked secret file: {path}")
    raw = path.read_text(encoding="utf-8").strip()
    if raw == "# placeholder until grafana profile is enabled":
        return "placeholder", None
    user_m = re.search(r"^GF_SECURITY_ADMIN_USER=admin\s*$", raw, re.MULTILINE)
    pw_m = re.search(r"^GF_SECURITY_ADMIN_PASSWORD=(?:'([^']+)'|([^\s'\"]+))\s*$", raw, re.MULTILINE)
    if not user_m or not pw_m:
        return "corrupt", None
    pw = pw_m.group(1) if pw_m.group(1) is not None else pw_m.group(2)
    if not pw:
        return "corrupt", None
    return "configured", pw


def derive_project_name(state_dir: pathlib.Path, mode: str) -> str:
    """Derive a checkout-scoped Compose project name bound to state_dir.

    Ensures separate checkouts (e.g. `fdc` vs `fdc-cli`) never share Compose
    projects, persistent volumes, or Grafana SQLite databases.
    """
    validated = validate_state_dir(state_dir)
    canonical = os.path.realpath(os.fspath(validated))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]
    return f"fdc-obs-{mode}-{digest}"


def prepare_state(
    state_dir: pathlib.Path,
    *,
    stack: str,
    mode: str,
    node_cubes: bool,
    project_name: str | None = None,
) -> None:
    state_dir = validate_state_dir(state_dir)
    if project_name is None:
        project_name = derive_project_name(state_dir, mode)

    # Keep state_dir and public/ traversable (0755) so non-root container UIDs
    # (e.g. Grafana UID 472 on Linux) can read public configs/dashboards, while
    # credentials stay strictly confined under secrets/ (0700 / 0600).
    # Pre-existing ancestor directories outside state_dir are never chmodded.
    ensure_owned_dir(state_dir, 0o755, allow_create_parent=True)
    public_dir = state_dir / "public"
    dash_dir = public_dir / "dashboards"
    secrets_dir = state_dir / "secrets"
    ensure_owned_dir(public_dir, 0o755)
    ensure_owned_dir(dash_dir, 0o755)
    ensure_owned_dir(secrets_dir, 0o700)

    # 1. Stage canonical public assets (0644) so Compose mounts are flat and readable by container UIDs.
    mal_src = resolve_canonical("skywalking-otel-rules-fdc.yaml", "skywalking-otel-rules-fdc.yaml")
    alerts_src = resolve_canonical("alerts/fdc-recording-and-alert-rules.yaml", "fdc-recording-and-alert-rules.yaml")
    panel_src = resolve_canonical("dashboards/fdc-control-panel.json", "fdc-control-panel.json")

    for src, dst in (
        (mal_src, public_dir / "skywalking-otel-rules-fdc.yaml"),
        (alerts_src, public_dir / "fdc-recording-and-alert-rules.yaml"),
        (panel_src, dash_dir / "fdc-control-panel.json"),
        (
            BUNDLE_DIR / "configs" / "grafana" / "dashboards" / "fdc-live-topology-and-traces.json",
            dash_dir / "fdc-live-topology-and-traces.json",
        ),
    ):
        atomic_write_private(dst, src.read_text(encoding="utf-8"), mode=0o644)

    # 2. Render active stack-specific OTel Collector config (0644 public) and record its
    # SHA-256 in public/collector.env so Compose recreates otel-collector on --stack / --node-cubes changes.
    collector_yaml = render_collector_config(stack=stack, node_cubes=node_cubes)
    collector_sha = hashlib.sha256(collector_yaml.encode("utf-8")).hexdigest()
    atomic_write_private(public_dir / "otel-collector.active.yaml", collector_yaml, mode=0o644)
    atomic_write_private(
        public_dir / "collector.env",
        f"FDC_OBS_COLLECTOR_CONFIG_SHA={collector_sha}\n",
        mode=0o644,
    )

    # 3. Reconcile ephemeral loopback-only credentials under secrets/ (0700 / 0600) deterministically.
    cred_path = secrets_dir / "credentials.txt"
    horizon_env = secrets_dir / "horizon.env"
    grafana_env = secrets_dir / "grafana.env"

    override_horizon = os.environ.get("FDC_HORIZON_PASSWORD", "")
    override_grafana = os.environ.get("FDC_GRAFANA_PASSWORD", "")
    if "'" in override_grafana or "\n" in override_grafana or "\r" in override_grafana:
        raise SystemExit("FDC_GRAFANA_PASSWORD must not contain single quotes or newlines")
    if "\n" in override_horizon or "\r" in override_horizon:
        raise SystemExit("FDC_HORIZON_PASSWORD must not contain newlines")

    recovery_hint = (
        f"To recover cleanly, run Compose down -v for project '{project_name}' and remove "
        f"'{secrets_dir}' (or set FDC_HORIZON_PASSWORD / FDC_GRAFANA_PASSWORD explicitly)."
    )

    existing_creds: dict[str, str] = {}
    has_creds_file = False
    if os.path.lexists(cred_path):
        if cred_path.is_symlink():
            raise SystemExit(f"refusing symlinked credentials file: {cred_path}")
        has_creds_file = True
        for line in cred_path.read_text(encoding="utf-8").splitlines():
            if ": " in line:
                k, v = line.split(": ", 1)
                existing_creds[k.strip()] = v.strip()

    horizon_state = _read_horizon_env_state(horizon_env)
    grafana_state, env_grafana_pw = _read_grafana_env_state(grafana_env)

    if horizon_state == "corrupt":
        raise SystemExit(f"corrupt Horizon secret file: {horizon_env}. {recovery_hint}")
    if grafana_state == "corrupt":
        raise SystemExit(f"corrupt Grafana secret file: {grafana_env}. {recovery_hint}")

    # Refuse inconsistent secret state rather than publishing unusable credentials.
    existing_horizon_pw = existing_creds.get("skywalking_password", "")
    if existing_horizon_pw.startswith("<"):
        existing_horizon_pw = ""
    existing_creds_grafana_pw = existing_creds.get("grafana_password", "")
    if existing_creds_grafana_pw.startswith("<"):
        existing_creds_grafana_pw = ""

    if horizon_state == "configured" and not override_horizon and not existing_horizon_pw:
        raise SystemExit(
            f"inconsistent credential state: {horizon_env} has a configured Argon2id admin hash "
            f"but {cred_path} is missing skywalking_password (Argon2id cannot be reversed). {recovery_hint}"
        )

    if (
        grafana_state == "configured"
        and has_creds_file
        and existing_creds_grafana_pw
        and env_grafana_pw != existing_creds_grafana_pw
        and not override_grafana
    ):
        raise SystemExit(
            f"inconsistent credential state: {grafana_env} and {cred_path} disagree on grafana_password. "
            f"{recovery_hint}"
        )

    # Resolve Horizon credential.
    need_sky = stack in ("skywalking", "all")
    horizon_pw: str | None = None
    if need_sky:
        if override_horizon:
            horizon_pw = override_horizon
        elif horizon_state == "configured":
            horizon_pw = existing_horizon_pw
        else:
            horizon_pw = existing_horizon_pw or secrets.token_urlsafe(18)

        if horizon_state != "configured" or bool(override_horizon):
            engine = detect_container_engine()
            pw_hash = hash_horizon_password(engine, horizon_pw)
            payload = json.dumps(
                [{"username": "admin", "passwordHash": pw_hash, "roles": ["admin"]}],
                separators=(",", ":"),
            )
            # Single-quote value so docker-compose env_file does not interpolate $argon2id$.
            atomic_write_private(horizon_env, f"HORIZON_AUTH_LOCAL_USERS='{payload}'\n", mode=0o600)
    else:
        if horizon_state == "configured":
            horizon_pw = existing_horizon_pw
        elif horizon_state == "missing":
            atomic_write_private(horizon_env, "HORIZON_AUTH_LOCAL_USERS='[]'\n", mode=0o600)

    # Resolve Grafana credential (and update persisted Grafana DB whenever a password is created or rotated
    # while an existing Grafana container or volume already holds grafana.db).
    need_graf = stack in ("grafana", "all")
    grafana_pw: str | None = None
    if need_graf:
        if override_grafana:
            grafana_pw = override_grafana
            if project_name and (grafana_state != "configured" or env_grafana_pw != override_grafana):
                engine = detect_container_engine()
                reset_grafana_persisted_password(engine, project_name, override_grafana)
            atomic_write_private(
                grafana_env,
                f"GF_SECURITY_ADMIN_USER=admin\nGF_SECURITY_ADMIN_PASSWORD='{grafana_pw}'\n",
                mode=0o600,
            )
        elif grafana_state == "configured":
            # Deterministically retain grafana.env password (even if credentials.txt was lost).
            grafana_pw = env_grafana_pw
        else:
            grafana_pw = existing_creds_grafana_pw or secrets.token_urlsafe(18)
            if project_name:
                engine = detect_container_engine()
                reset_grafana_persisted_password(engine, project_name, grafana_pw)
            atomic_write_private(
                grafana_env,
                f"GF_SECURITY_ADMIN_USER=admin\nGF_SECURITY_ADMIN_PASSWORD='{grafana_pw}'\n",
                mode=0o600,
            )
    else:
        if grafana_state == "configured":
            grafana_pw = env_grafana_pw
        elif grafana_state == "missing":
            atomic_write_private(
                grafana_env,
                "# placeholder until grafana profile is enabled\n",
                mode=0o600,
            )

    otlp_lines = (
        "otlp_grpc_endpoint: http://127.0.0.1:4317\notlp_http_endpoint: http://127.0.0.1:4318\n"
        if mode == "attach"
        else "otlp_endpoints: compose-private (isolated demo network)\n"
    )
    cred_body = (
        f"mode: {mode}\n"
        f"stack: {stack}\n"
        f"skywalking_3d_map: {HORIZON_LOOPBACK_ORIGIN}/3d/map\n"
        f"skywalking_url: {HORIZON_LOOPBACK_ORIGIN}\n"
        f"skywalking_username: admin\n"
        f"skywalking_password: {horizon_pw if horizon_pw else '<not enabled in current stack>'}\n"
        f"grafana_url: http://127.0.0.1:3000\n"
        f"grafana_username: admin\n"
        f"grafana_password: {grafana_pw if grafana_pw else '<not enabled in current stack>'}\n"
        f"prometheus_url: http://127.0.0.1:9090\n"
        f"{otlp_lines}"
    )
    atomic_write_private(cred_path, cred_body, mode=0o600)

    print(f"observability: prepared stack={stack} mode={mode} node_cubes={node_cubes} collector_sha={collector_sha[:12]}")
    print(f"observability: private loopback credentials written to {cred_path} (chmod 600)")


def sync_horizon_templates(state_dir: pathlib.Path, *, retries: int = 20) -> None:
    """Authenticate directly to fixed loopback Horizon UI (no proxies, no redirects)
    and sync mounted FDC templates into OAP."""
    state_dir = validate_state_dir(state_dir)
    cred_path = state_dir / "secrets" / "credentials.txt"
    if not os.path.lexists(cred_path) or cred_path.is_symlink() or not cred_path.is_file():
        raise SystemExit(f"missing or invalid credentials file: {cred_path}")
    creds: dict[str, str] = {}
    for line in cred_path.read_text(encoding="utf-8").splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            creds[k.strip()] = v.strip()

    username = creds.get("skywalking_username", "")
    password = creds.get("skywalking_password", "")
    if not username or not password or password.startswith("<"):
        raise SystemExit(f"SkyWalking credentials are not configured in {cred_path}")

    last_err: Exception | None = None
    for _ in range(retries):
        try:
            cj = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                _NoRedirectHandler(),
                urllib.request.HTTPCookieProcessor(cj),
            )
            login_req = urllib.request.Request(
                f"{HORIZON_LOOPBACK_ORIGIN}/api/auth/login",
                data=json.dumps({"username": username, "password": password}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(login_req, timeout=10) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"Horizon login HTTP {resp.status}")
            sync_req = urllib.request.Request(
                f"{HORIZON_LOOPBACK_ORIGIN}/api/admin/templates/sync-all",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(sync_req, timeout=15) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"Horizon sync-all HTTP {resp.status}")
            print("observability: synced FDC 3D map and FDC Fleet layer templates into SkyWalking OAP")
            return
        except (urllib.error.URLError, RuntimeError, TimeoutError) as err:
            last_err = err
            time.sleep(2)
    raise SystemExit(f"failed to sync Horizon UI templates after {retries} attempts: {last_err}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Prepare collector config, canonical assets, and credentials")
    p_prep.add_argument("--state-dir", type=pathlib.Path, required=True)
    p_prep.add_argument("--stack", choices=("all", "skywalking", "grafana"), default="all")
    p_prep.add_argument("--mode", choices=("attach", "demo"), default="attach")
    p_prep.add_argument("--node-cubes", choices=("true", "false"), default="true")
    p_prep.add_argument("--project-name", default=None, help="Compose project name (default: fdc-obs-<mode>)")

    p_sync = sub.add_parser("sync-horizon", help="Sync mounted FDC templates into running SkyWalking OAP")
    p_sync.add_argument("--state-dir", type=pathlib.Path, required=True)

    p_proj = sub.add_parser("project-name", help="Print checkout-scoped Compose project name")
    p_proj.add_argument("--state-dir", type=pathlib.Path, required=True)
    p_proj.add_argument("--mode", choices=("attach", "demo"), default="attach")

    sub.add_parser("engine", help="Print detected container engine (docker or podman)")

    args = parser.parse_args()
    if args.cmd == "engine":
        print(detect_container_engine())
        return 0
    if args.cmd == "project-name":
        print(derive_project_name(args.state_dir, args.mode))
        return 0
    if args.cmd == "prepare":
        prepare_state(
            args.state_dir,
            stack=args.stack,
            mode=args.mode,
            node_cubes=args.node_cubes == "true",
            project_name=args.project_name,
        )
        return 0
    if args.cmd == "sync-horizon":
        sync_horizon_templates(args.state_dir)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
