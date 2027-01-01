#!/usr/bin/env python3
"""Validate public distribution metadata with Python 3.11+."""
import argparse
import json
from pathlib import Path
import re
import sys
import tomllib


ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/0markill/fdc-cli"
TARGETS = {
    "aarch64-apple-darwin": "tar.gz",
    "x86_64-apple-darwin": "tar.gz",
    "x86_64-unknown-linux-gnu": "tar.gz",
    "x86_64-pc-windows-msvc": "zip",
}
OPTIONAL_TARGETS = {
    "aarch64-unknown-linux-gnu": "tar.gz",
}
COMPONENTS = {"gateway", "relay", "host", "adapter-tools"}
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
SHA256 = r"[0-9a-f]{64}"
UNPUBLISHED_HASH = "0" * 64
COMMANDS = """
create join apply init status doctor context invite devices host relay discover
catalog models deploy undeploy adapter route gateway provider integrations run
job session token profile update
""".split()


def require(condition, location, message):
    if not condition:
        raise ValueError(f"{location}: {message}")


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "JSON object", f"duplicate key {key!r}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def read_json(location):
    try:
        return json.loads(
            (ROOT / location).read_text(encoding="utf-8"),
            object_pairs_hook=strict_object,
            parse_constant=invalid_constant,
        )
    except ValueError as error:
        raise ValueError(f"{location}: {error}") from error


def fields(value, location, **expected):
    require(type(value) is dict, location, "expected an object")
    for key, kind in expected.items():
        require(type(value.get(key)) is kind, f"{location}.{key}", f"expected {kind.__name__}")


def validate_plugin_value(value, rule, location, schema):
    """Apply the JSON Schema keywords used by the bundled integration schema."""
    if "$ref" in rule:
        definition = rule["$ref"].removeprefix("#/$defs/")
        validate_plugin_value(value, schema["$defs"][definition], location, schema)
    if "type" in rule:
        expected = {"object": dict, "array": list, "integer": int, "string": str}
        require(type(value) is expected[rule["type"]], location, f"expected {rule['type']}")
    if "const" in rule:
        require(type(value) is type(rule["const"]) and value == rule["const"],
                location, f"expected {rule['const']!r}")
    if "enum" in rule:
        require(value in rule["enum"], location, "unsupported value")
    if "pattern" in rule:
        require(re.search(rule["pattern"], value), location, "invalid format")
    if "not" in rule:
        require(not re.search(rule["not"]["pattern"], value), location, "invalid format")

    if isinstance(value, dict):
        for field in rule.get("required", []):
            require(field in value, location, f"missing {field}")
        properties = rule.get("properties", {})
        if rule.get("additionalProperties") is False:
            require(not (value.keys() - properties.keys()), location, "unknown fields")
        require(len(value) >= rule.get("minProperties", 0), location, "expected more fields")
        for key in value.keys() & properties.keys():
            validate_plugin_value(value[key], properties[key], f"{location}.{key}", schema)
        if "if" in rule:
            try:
                validate_plugin_value(value, rule["if"], location, schema)
            except ValueError:
                pass
            else:
                validate_plugin_value(value, rule["then"], location, schema)
    if isinstance(value, list):
        for index, item in enumerate(value):
            validate_plugin_value(item, rule["items"], f"{location}[{index}]", schema)
        if rule.get("uniqueItems"):
            require(len(value) == len(set(value)), location, "duplicate items")


def verify_plugins():
    location = "plugins/schema/integration-manifest.v1.json"
    schema = read_json(location)
    fields(schema, location, required=list, properties=dict)
    plugins = {}
    for directory in sorted((ROOT / "plugins").iterdir()):
        if not directory.is_dir() or directory.name == "schema":
            continue
        path = directory / "integration.toml"
        location = path.relative_to(ROOT).as_posix()
        try:
            plugin = tomllib.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise ValueError(f"{location}: {error}") from error
        validate_plugin_value(plugin, schema, location, schema)
        require(plugin["id"] == directory.name, location, "plugin ID must match directory")
        plugins[location] = plugin
    require(plugins, "plugins", "no integration manifests")
    return plugins


def verify_marketplace(plugins):
    location = "marketplace/manifest.v1.json"
    manifest = read_json(location)
    fields(manifest, location, schema_version=int, catalog_id=str, rollback_epoch=int,
           signature_scheme=str, core_distribution=dict, optional_components=list,
           marketplace_channels=list, discovered_plugin_manifests=list)
    require(manifest["schema_version"] == 1, location, "expected schema version 1")
    require(bool(manifest["catalog_id"]) and manifest["rollback_epoch"] > 0 and
            manifest["signature_scheme"] == "ed25519", location, "invalid catalog identity or signature metadata")
    paths = manifest["discovered_plugin_manifests"]
    require(all(type(path) is str for path in paths) and
            len(paths) == len(plugins) and set(paths) == plugins.keys(),
            location, "discovered manifests must match the plugin directory")

    core = manifest["core_distribution"]
    fields(core, f"{location}.core_distribution", id=str, binaries=list,
           includes_plugin_manifests_dir=str, forbids_runtime_dependencies=list,
           default_relay_mode=str, default_host_resource_limits=str)
    require(core["id"] == "fdc-core-cli" and core["binaries"] == ["fdc"] and
            core["includes_plugin_manifests_dir"] == "plugins" and
            core["default_relay_mode"] == "off" and core["default_host_resource_limits"] == "uncapped",
            location, "invalid core distribution contract")
    forbidden = core["forbids_runtime_dependencies"]
    require(all(type(name) is str for name in forbidden) and
            set(forbidden) >= {"torch", "libllama", "libggml", "fdc-relay", "fdc-gateway"},
            location, "missing forbidden core runtime dependencies")

    component_ids = set()
    for component in manifest["optional_components"]:
        fields(component, location, id=str, kind=str, oci_target=str, self_hostable=bool)
        component_id = component["id"]
        require(component_id not in component_ids and component["oci_target"] == component_id and
                component["self_hostable"], location, f"invalid component {component_id!r}")
        component_ids.add(component_id)
        if component["kind"] == "rust-non-worker":
            require(component.get("binary") == component_id, location, "invalid component binary")
        else:
            require(component["kind"] == "python-optional" and
                    component.get("project_dir") == f"tools/{component_id}", location,
                    "invalid Python component project")
    require(component_ids == {"fdc-gateway", "fdc-relay", "fdc-adapter-tools"},
            location, "unexpected optional component inventory")

    channels = set()
    for entry in manifest["marketplace_channels"]:
        fields(entry, location, channel=str, plugin_id=str, manifest_path=str,
               install_mode=str, default_config_mode=str)
        plugin = plugins.get(entry["manifest_path"])
        require(plugin and plugin["id"] == entry["plugin_id"], location, "invalid channel plugin reference")
        require(bool(entry["channel"]) and entry["channel"] not in channels and
                entry["install_mode"] in {"plugin-marketplace", "mcp-registry"} and
                entry["default_config_mode"] == "session_only", location, "invalid marketplace channel")
        channels.add(entry["channel"])
    require(channels, location, "missing marketplace channels")


def validate_asset(asset, archive, download, location):
    fields(asset, location, archive=str, url=str)
    require(asset["archive"] == archive and asset["url"] == f"{download}/{archive}",
            location, f"invalid URL or filename for {archive}")
    checksum = asset.get("sha256")
    require("sha256" in asset and (checksum is None or
            (type(checksum) is str and re.fullmatch(SHA256, checksum) and checksum != UNPUBLISHED_HASH)),
            location, "expected a SHA-256 hash or null for an unpublished asset")


def verify_release():
    location = "releases/latest.json"
    release = read_json(location)
    fields(release, location, schema_version=int, version=str, tag=str, release_url=str,
           changelog_url=str, checksums_url=str, targets=dict)
    require(release["schema_version"] == 1, location, "expected schema version 1")
    version, tag = release["version"], release["tag"]
    require(re.fullmatch(VERSION, version) and tag == f"v{version}", location, "invalid release version or tag")
    download = f"{REPOSITORY}/releases/download/{tag}"
    require(release["release_url"] == f"{REPOSITORY}/releases/tag/{tag}" and
            release["checksums_url"] == f"{download}/SHA256SUMS" and
            release["changelog_url"].split("#", 1)[0] == f"{REPOSITORY}/blob/{tag}/CHANGELOG.md",
            location, "invalid release, checksum, or changelog URL")

    targets = release["targets"]
    allowed_targets = {**TARGETS, **OPTIONAL_TARGETS}
    require(
        TARGETS.keys() <= targets.keys() <= allowed_targets.keys(),
        location,
        "unexpected release target inventory",
    )
    for triple, target in targets.items():
        extension = allowed_targets[triple]
        target_location = f"{location}.targets.{triple}"
        validate_asset(target, f"fdc-{triple}.{extension}", download, target_location)
        fields(target, target_location, components=dict)
        components = target["components"]
        require(components.keys() == COMPONENTS, target_location, "unexpected installer component inventory")
        for name, component in components.items():
            validate_asset(component, f"fdc-{name}-{triple}.{extension}", download, f"{target_location}.{name}")
    return release


def verify_packages(release):
    location = "scoop/fdc.json"
    scoop = read_json(location)
    fields(scoop, location, version=str, description=str, homepage=str, license=str,
           architecture=dict, bin=str)
    require(scoop["version"] == release["version"] and scoop["bin"] == "fdc.exe",
            location, "version or installed executable differs from release index")
    require(scoop["architecture"].keys() == {"64bit"}, location, "expected only a 64-bit Windows package")
    windows = scoop["architecture"]["64bit"]
    fields(windows, location, url=str, hash=str)
    target = release["targets"]["x86_64-pc-windows-msvc"]
    require(windows["url"] == target["url"] and windows["hash"] == (target["sha256"] or UNPUBLISHED_HASH),
            location, "URL or hash differs from release index")

    location = "Formula/fdc.rb"
    formula = (ROOT / location).read_text(encoding="utf-8")
    require(re.findall(r'^\s*version "([^"]+)"', formula, re.MULTILINE) == [release["version"]],
            location, "version differs from release index")
    downloads = re.findall(r'^\s*url "([^"]+)"\n\s*sha256 "([0-9a-f]{64})"', formula, re.MULTILINE)
    expected = {(asset["url"], asset["sha256"] or UNPUBLISHED_HASH)
                for triple, asset in release["targets"].items() if triple != "x86_64-pc-windows-msvc"}
    require(len(downloads) == len(expected) and set(downloads) == expected,
            location, "URLs or hashes differ from release index")


def mentions(text, value):
    return re.search(rf"(?<![\w-]){re.escape(value)}(?![\w-])", text)


def verify_docs(docs, plugins):
    for plugin in plugins.values():
        path = docs / "integrations" / f"{plugin['id']}.md"
        text = path.read_text(encoding="utf-8")
        for value in (plugin["protocol"], plugin["config_transform"]["kind"]):
            require(mentions(text, value), path.relative_to(ROOT), f"missing {value!r}")

    path = docs / "reference" / "cli.md"
    text = path.read_text(encoding="utf-8")
    missing = [name for name in COMMANDS
               if not re.search(rf"\bfdc[ \t]+{name}(?![\w-])", text)]
    require(not missing, path.relative_to(ROOT), f"missing commands: {', '.join(missing)}")


def verify_observability():
    root_tilt = ROOT / "Tiltfile"
    require(root_tilt.is_file(), "Tiltfile", "missing root Tiltfile")
    require(
        'include("./deploy/observability/Tiltfile")' in root_tilt.read_text(encoding="utf-8"),
        "Tiltfile",
        "root Tiltfile must delegate to ./deploy/observability/Tiltfile",
    )

    obs = ROOT / "deploy/observability"
    required_files = [
        "Tiltfile",
        "compose.yaml",
        "compose.attach.yaml",
        "compose.demo.yaml",
        "prepare.py",
        "demo_emitter.py",
        "configs/prometheus.yaml",
        "configs/tempo.yaml",
        "configs/loki.yaml",
        "configs/grafana/provisioning/datasources/datasources.yaml",
        "configs/grafana/provisioning/dashboards/dashboards.yaml",
        "configs/grafana/dashboards/fdc-live-topology-and-traces.json",
        "configs/skywalking/infra-3d-config.json",
        "configs/skywalking/otlp-general-layer.json",
        "configs/skywalking/lal-otlp-general.yaml",
        "canonical/metric-coverage.yaml",
        "canonical/skywalking-otel-rules-fdc.yaml",
        "canonical/fdc-control-panel.json",
        "canonical/fdc-recording-and-alert-rules.yaml",
    ]
    for rel in required_files:
        require((obs / rel).is_file(), f"deploy/observability/{rel}", "missing required showcase file")

    for forbidden in ("credentials.txt", "horizon.env", "grafana.env"):
        require(not (obs / forbidden).exists(), f"deploy/observability/{forbidden}", "runtime secret must not be committed")

    for compose_rel in ("compose.yaml", "compose.attach.yaml", "compose.demo.yaml"):
        compose_text = (obs / compose_rel).read_text(encoding="utf-8")
        images = re.findall(r"^\s+image:\s*(\S+)\s*$", compose_text, re.MULTILINE)
        if compose_rel == "compose.yaml":
            require(len(images) >= 8, f"deploy/observability/{compose_rel}", "expected all 8 showcase service images")
        elif compose_rel == "compose.demo.yaml":
            require(len(images) >= 1, f"deploy/observability/{compose_rel}", "expected demo emitter image")
            require(
                not re.search(r"^\s+ports\s*:", compose_text, re.MULTILINE),
                f"deploy/observability/{compose_rel}",
                "demo mode must keep OTLP ingestion Compose-private with no published ports",
            )
        for image in images:
            require(
                bool(re.search(r"@sha256:[0-9a-f]{64}$", image)),
                f"deploy/observability/{compose_rel}",
                f"image must be digest-pinned: {image}",
            )
        for port_line in re.findall(r"^\s+-\s+([0-9.:]+:[0-9]+)\s*$", compose_text, re.MULTILINE):
            require(
                port_line.startswith("127.0.0.1:"),
                f"deploy/observability/{compose_rel}",
                f"host port must bind loopback only: {port_line}",
            )

    for json_rel in (
        "deploy/observability/configs/grafana/dashboards/fdc-live-topology-and-traces.json",
        "deploy/observability/configs/skywalking/infra-3d-config.json",
        "deploy/observability/configs/skywalking/otlp-general-layer.json",
        "deploy/observability/canonical/fdc-control-panel.json",
    ):
        read_json(json_rel)

    # Independent 34/34 metric catalog parity across manifest, Grafana panel,
    # SkyWalking MAL rules, AND Horizon UI FDC Fleet dashboard widgets.
    manifest_lines = (obs / "canonical/metric-coverage.yaml").read_text(encoding="utf-8").splitlines()
    catalog = set()
    in_metrics = False
    for line in manifest_lines:
        if line == "metrics:":
            in_metrics = True
            continue
        if line == "status_fields:":
            break
        if in_metrics and line.startswith("  - name: "):
            catalog.add(line.removeprefix("  - name: ").strip().replace(".", "_"))
    require(len(catalog) >= 34, "deploy/observability/canonical/metric-coverage.yaml", f"expected >= 34 metrics, got {len(catalog)}")

    mal_text = (obs / "canonical/skywalking-otel-rules-fdc.yaml").read_text(encoding="utf-8")
    mal_sources = set()
    mal_outputs = set()
    for line in mal_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- name: "):
            mal_outputs.add("fdc_otlp_" + stripped.removeprefix("- name: ").strip())
        if stripped.startswith("exp: "):
            source = stripped.removeprefix("exp: ").split(".", 1)[0]
            require(source not in mal_sources, "deploy/observability/canonical/skywalking-otel-rules-fdc.yaml", f"duplicate MAL source {source}")
            mal_sources.add(source)
    require(
        mal_sources == catalog,
        "deploy/observability/canonical/skywalking-otel-rules-fdc.yaml",
        f"MAL metric mismatch: missing={sorted(catalog - mal_sources)} extra={sorted(mal_sources - catalog)}",
    )

    horizon_layer = read_json("deploy/observability/configs/skywalking/otlp-general-layer.json")
    horizon_exprs = "\n".join(
        expr
        for widget in horizon_layer.get("dashboards", {}).get("service", [])
        for expr in widget.get("expressions", [])
    )
    missing_horizon = sorted(name for name in mal_outputs if not re.search(rf"\b{re.escape(name)}\b", horizon_exprs))
    require(
        not missing_horizon,
        "deploy/observability/configs/skywalking/otlp-general-layer.json",
        f"Horizon FDC Fleet widgets missing MAL outputs: {missing_horizon}",
    )

    panel_text = (obs / "canonical/fdc-control-panel.json").read_text(encoding="utf-8")
    panel_metrics = set()
    for line in panel_text.splitlines():
        if '"expr":' not in line and '"query":' not in line:
            continue
        starts = [line.find(prefix) for prefix in ("fdc_", "gen_ai_") if line.find(prefix) != -1]
        if not starts:
            continue
        candidate = line[min(starts):]
        match = re.match(r"[A-Za-z0-9_]+", candidate)
        if not match:
            continue
        name = match.group(0)
        for suffix in ("_bucket", "_sum", "_count", "_total", "_seconds"):
            if name.endswith(suffix):
                name = name[: -len(suffix)]
        panel_metrics.add(name)
    require(
        panel_metrics == catalog,
        "deploy/observability/canonical/fdc-control-panel.json",
        f"Control Panel metric mismatch: missing={sorted(catalog - panel_metrics)} extra={sorted(panel_metrics - catalog)}",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-docs", action="store_true", help="check distribution metadata only")
    args = parser.parse_args()
    try:
        plugins = verify_plugins()
        verify_marketplace(plugins)
        release = verify_release()
        verify_packages(release)
        verify_observability()
        docs = ROOT / "docs/src/content/docs"
        if not args.skip_docs and docs.is_dir():
            verify_docs(docs, plugins)
            docs_status = f" and docs for {len(COMMANDS)} commands"
        else:
            docs_status = " (docs skipped)"
    except (OSError, ValueError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1

    print(f"Verified {len(plugins)} integrations, marketplace, observability showcase, and release metadata{docs_status}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
