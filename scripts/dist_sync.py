#!/usr/bin/env python3
"""Stamp the distribution templates from a finalized, checksum-listed release directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from verify import REPOSITORY, ROOT, SHA256, VERSION, read_json, require, verify_packages, verify_release


def read_checksums(path):
    checksums = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9A-Fa-f]{64})\s+\*?(\S+)", line)
        require(match, path, f"invalid checksum entry {line!r}")
        checksum, name = match.groups()
        require(name not in checksums, path, f"duplicate checksum for {name}")
        checksums[name] = checksum.lower()
    return checksums


def release_asset_hash(asset, directory, checksums, *, required):
    name = asset["archive"]
    expected = checksums.get(name)
    if not required and expected is None and not (directory / name).exists():
        return None
    require(expected and re.fullmatch(SHA256, expected), directory / "SHA256SUMS", f"missing {name}")
    with (directory / name).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    require(actual == expected, directory / name, "SHA-256 mismatch")
    return actual


def sync(directory, version):
    release = verify_release()
    verify_packages(release)
    old_version = release["version"]
    version = version or old_version
    require(re.fullmatch(VERSION, version), "--version", "expected X.Y.Z")
    tag = f"v{version}"
    downloads = f"{REPOSITORY}/releases/download/{tag}"
    checksums = read_checksums(directory / "SHA256SUMS")
    replacements = {}

    for target in release["targets"].values():
        for asset in [target, *target["components"].values()]:
            old_url = asset["url"]
            asset["url"] = f"{downloads}/{asset['archive']}"
            asset["sha256"] = release_asset_hash(asset, directory, checksums, required=asset is target)
            replacements[old_url] = asset

    release.update(version=version, tag=tag, release_url=f"{REPOSITORY}/releases/tag/{tag}",
                   checksums_url=f"{downloads}/SHA256SUMS")
    if version != old_version:
        release["changelog_url"] = f"{REPOSITORY}/blob/{tag}/CHANGELOG.md"

    formula_path = ROOT / "Formula/fdc.rb"
    formula = formula_path.read_text(encoding="utf-8")
    formula = formula.replace(f'version "{old_version}"', f'version "{version}"', 1)

    def stamp_formula(match):
        asset = replacements[match["url"]]
        return f'url "{asset["url"]}"{match["separator"]}sha256 "{asset["sha256"]}"'

    formula = re.sub(
        rf'url "(?P<url>[^"]+)"(?P<separator>\n[ \t]+)sha256 "{SHA256}"', stamp_formula, formula
    )
    scoop = read_json("scoop/fdc.json")
    scoop["version"] = version
    windows = release["targets"]["x86_64-pc-windows-msvc"]
    scoop["architecture"]["64bit"].update(url=windows["url"], hash=windows["sha256"])

    # Every asset is checked before writing any version or digest.
    formula_path.write_text(formula, encoding="utf-8")
    for location, data in (("scoop/fdc.json", scoop), ("releases/latest.json", release)):
        (ROOT / location).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    verify_packages(verify_release())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="directory with release archives and SHA256SUMS")
    parser.add_argument("--version", help="release version without the v prefix; defaults to the index version")
    args = parser.parse_args()
    try:
        sync(args.assets, args.version)
    except (OSError, ValueError) as error:
        print(f"Metadata sync failed: {error}", file=sys.stderr)
        return 1
    print("Stamped Homebrew, Scoop, and the release index.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
