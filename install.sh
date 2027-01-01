#!/bin/sh
set -eu
umask 077

usage() {
    cat <<'HELP'
Usage: install.sh [--version <vX.Y.Z|latest>] [--install-dir <dir>]
                  [--components <gateway,relay,host,adapter-tools>]
                  [--backends <auto|none|cpu|slug,...>]
                  [--core-sha256 <64-hex>] [--mirror <base-url>]
                  [--dry-run] [--help]

Defaults: FDC_VERSION or latest, FDC_INSTALL_DIR or $HOME/.local/bin,
          FDC_BACKENDS or auto,
          FDC_MIRROR or https://github.com/0markill/fdc-cli/releases.
The core CLI and plugins are always included. Optional components stay in
components/<name> under the install directory. When host is selected, the
signed fdc binary automatically detects your hardware and downloads matching
ggml backend bundles unless --backends none is passed.
HELP
}

fail() {
    printf 'fdc installer: %s\n' "$*" >&2
    exit 1
}

version=${FDC_VERSION:-latest}
install_dir=${FDC_INSTALL_DIR:-}
mirror=${FDC_MIRROR:-https://github.com/0markill/fdc-cli/releases}
components=
backends=${FDC_BACKENDS:-auto}
core_sha256=${FDC_CORE_SHA256:-}
dry_run=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        --version|--install-dir|--components|--backends|--core-sha256|--mirror)
            [ "$#" -ge 2 ] && [ -n "$2" ] || fail "$1 requires a value"
            case "$1" in
                --version) version=$2 ;;
                --install-dir) install_dir=$2 ;;
                --components) components=$2 ;;
                --backends) backends=$2 ;;
                --core-sha256) core_sha256=$2 ;;
                --mirror) mirror=$2 ;;
            esac
            shift 2
            ;;
        --dry-run) dry_run=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) fail "unknown option $1 (see --help)" ;;
    esac
done

case "$backends" in
    *[[:space:]]*|,*|*,|*,,*) fail 'invalid --backends specification' ;;
esac
if [ -n "$core_sha256" ]; then
    printf '%s\n' "$core_sha256" | LC_ALL=C awk '
        NR == 1 && /^[0-9a-fA-F]{64}$/ { valid = 1 }
        END { exit !(NR == 1 && valid) }
    ' || fail '--core-sha256 must be a 64-character hex SHA-256 digest'
    core_sha256=$(printf '%s' "$core_sha256" | tr '[:upper:]' '[:lower:]')
fi

if [ -z "$install_dir" ]; then
    [ -n "${HOME:-}" ] || fail 'set HOME or pass --install-dir'
    install_dir=$HOME/.local/bin
fi
case "$install_dir" in
    /*) ;;
    *) install_dir=$PWD/$install_dir ;;
esac

case "$components" in
    ,*|*,|*,,*) fail 'empty component name' ;;
esac
component_list=
remaining=$components
while [ -n "$remaining" ]; do
    component=${remaining%%,*}
    case "$component" in
        gateway|relay|host|adapter-tools) ;;
        *) fail "unknown component: $component" ;;
    esac
    case " $component_list " in
        *" $component "*) fail "duplicate component: $component" ;;
    esac
    component_list="$component_list $component"
    case "$remaining" in
        *,*) remaining=${remaining#*,} ;;
        *) remaining= ;;
    esac
done

while [ "${mirror%/}" != "$mirror" ]; do mirror=${mirror%/}; done
case "$mirror" in
    https://?*|http://?*) ;;
    *) fail 'mirror must use an HTTP or HTTPS base URL' ;;
esac
case "$mirror" in
    *[[:space:]]*|*\?*|*\#*) fail 'invalid mirror base URL' ;;
esac
case "$version" in
    latest) download=$mirror/latest/download ;;
    *)
        printf '%s\n' "$version" | LC_ALL=C awk '
            NR == 1 && /^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/ { valid = 1 }
            END { exit !(NR == 1 && valid) }
        ' || fail 'version must be latest or vX.Y.Z'
        download=$mirror/download/$version
        ;;
esac

os=$(uname -s | tr '[:upper:]' '[:lower:]')
arch=$(uname -m)
case "$arch" in
    arm64|aarch64) arch=aarch64 ;;
    x86_64|amd64) arch=x86_64 ;;
esac
case "$os:$arch" in
    darwin:aarch64|darwin:x86_64) target=$arch-apple-darwin ;;
    linux:x86_64|linux:aarch64) target=$arch-unknown-linux-gnu ;;
    *) fail "no release for $os/$arch" ;;
esac
core=fdc-$target.tar.gz

if [ "$dry_run" -eq 1 ]; then
    printf 'Install directory: %s\nDownload: %s/SHA256SUMS\nDownload: %s/%s\n' \
        "$install_dir" "$download" "$download" "$core"
    for component in $component_list; do
        printf 'Download: %s/fdc-%s-%s.tar.gz\n' "$download" "$component" "$target"
    done
    case " $component_list " in
        *" host "*)
            if [ "$backends" != none ]; then
                printf 'Run: %s/fdc host install-backends --backends %s\n' "$install_dir" "$backends"
            fi
            ;;
    esac
    exit 0
fi

for tool in curl tar; do
    command -v "$tool" >/dev/null 2>&1 || fail "$tool is required"
done
if command -v shasum >/dev/null 2>&1; then
    archive_hash() { shasum -a 256 < "$1"; }
elif command -v sha256sum >/dev/null 2>&1; then
    archive_hash() { sha256sum < "$1"; }
else
    fail 'shasum or sha256sum is required'
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/fdc-download.XXXXXXXX")
stage=
lock=
publishing=0
committed=0

cleanup() {
    result=$?
    trap - 0
    trap '' HUP INT TERM
    if [ "$publishing" -eq 1 ] && [ "$committed" -eq 0 ]; then
        rollback_failed=0
        for entry in $binary_entries; do
            if [ ! -e "$stage/new/$entry" ]; then
                if [ -f "$stage/backup/$entry" ]; then
                    mv -f "$stage/backup/$entry" "$install_dir/$entry" || rollback_failed=1
                else
                    rm -f "$install_dir/$entry" || rollback_failed=1
                fi
            fi
        done
        for entry in plugins $component_entries; do
            if [ -e "$stage/backup/$entry" ]; then
                rm -rf "$install_dir/$entry" &&
                    mv "$stage/backup/$entry" "$install_dir/$entry" || rollback_failed=1
            elif [ ! -e "$stage/new/$entry" ]; then
                rm -rf "$install_dir/$entry" || rollback_failed=1
            fi
        done
        if [ -n "$component_entries" ]; then
            rmdir "$install_dir/components" 2>/dev/null || :
        fi
        if [ "$rollback_failed" -eq 1 ]; then
            printf 'Restore the remaining backups under %s before retrying.\n' "$stage/backup" >&2
            stage=
            result=1
        fi
    fi
    [ -z "$stage" ] || rm -rf "$stage"
    [ -z "$lock" ] || rmdir "$lock"
    rm -rf "$work"
    exit "$result"
}
trap cleanup 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

fetch() {
    curl --disable --fail --silent --show-error --location \
        --proto "=$protocols" --proto-redir "=$protocols" --output "$work/$1" "$download/$1"
}
case "$mirror" in
    https:*) protocols=https ;;
    *) protocols=http,https ;;
esac
fetch SHA256SUMS

unpack() {
    asset=$1
    destination=$2
    allow_symlinks=${3:-0}
    expected=$(LC_ALL=C awk -v asset="$asset" '
        { sub(/\r$/, ""); name = $2; sub(/^\*/, "", name) }
        name == asset {
            if (NF != 2 || length($1) != 64 || $1 ~ /[^[:xdigit:]]/) invalid = 1
            count++
            hash = tolower($1)
        }
        END { if (count != 1 || invalid) exit 1; print hash }
    ' "$work/SHA256SUMS") || fail "missing, malformed, or duplicate checksum for $asset"
    fetch "$asset"

    actual=$(archive_hash "$work/$asset")
    [ "${actual%% *}" = "$expected" ] || fail "SHA-256 mismatch for $asset"

    # Check member names and types before extraction. The archive is private and
    # unchanged between listing and extraction.
    LC_ALL=C tar -tzf "$work/$asset" > "$work/names"
    LC_ALL=C awk '
        {
            if ($0 ~ /^\//) exit 1
            sub(/^\.\//, "")
            sub(/\/$/, "")
            if ($0 == "" || $0 == ".") next
            if ($0 !~ /^[A-Za-z0-9_.+-]+(\/[A-Za-z0-9_.+-]+)*$/ ||
                $0 ~ /(^|\/)\.\.?($|\/)/ || seen[$0]++) exit 1
        }
    ' "$work/names" || fail "unsafe archive path in $asset"
    LC_ALL=C tar -tvzf "$work/$asset" > "$work/types"
    LC_ALL=C awk -v allow_links="$allow_symlinks" '
        FNR == NR { names++; next }
        {
            types++
            if (substr($0, 2, 9) ~ /[sStT]/) bad = 1
            if (allow_links == 1 && $0 ~ /^l/) {
                if ($0 !~ / -> / || $0 ~ / -> \// || $0 ~ / -> .*\.\./) bad = 1
            } else if ($0 !~ /^[-d]/) {
                bad = 1
            }
        }
        END { exit !(names && names == types && !bad) }
    ' "$work/names" "$work/types" || fail "unsafe archive entry in $asset"

    mkdir -p "$destination"
    tar --no-same-owner --no-same-permissions -xzf "$work/$asset" -C "$destination"
}

unpack "$core" "$work/core"
if [ -n "$core_sha256" ]; then
    actual_core=$(archive_hash "$work/$core")
    [ "${actual_core%% *}" = "$core_sha256" ] || fail "pinned --core-sha256 mismatch for $core"
fi
[ -f "$work/core/fdc" ] && [ -s "$work/core/fdc" ] || fail 'archive is missing fdc'
[ -d "$work/core/plugins" ] || fail 'archive is missing plugins/'
component_entries=
component_binaries=
for component in $component_list; do
    entry=components/$component
    allow_links=0
    [ "$component" = host ] && allow_links=1
    unpack "fdc-$component-$target.tar.gz" "$work/$entry" "$allow_links"
    component_entries="$component_entries $entry"
    case "$component" in
        gateway|relay)
            binary=fdc-$component
            [ -f "$work/$entry/$binary" ] && [ -s "$work/$entry/$binary" ] ||
                fail "archive is missing $binary"
            component_binaries="$component_binaries $binary"
            ;;
    esac
done
binary_entries="$component_binaries fdc"

mkdir -p "$install_dir"
install_dir=$(cd "$install_dir" && pwd -P)
[ "$install_dir" != / ] || fail 'the filesystem root cannot be the install directory'
mkdir "$install_dir/.fdc-install.lock" ||
    fail "another installation is active or left a lock at $install_dir/.fdc-install.lock"
lock=$install_dir/.fdc-install.lock
stage=$(mktemp -d "$install_dir/.fdc-stage.XXXXXXXX")
mkdir "$stage/new" "$stage/backup"
install -m 0755 "$work/core/fdc" "$stage/new/fdc"
cp -R "$work/core/plugins" "$stage/new/plugins"

for entry in $binary_entries; do
    [ ! -L "$install_dir/$entry" ] &&
        { [ ! -e "$install_dir/$entry" ] || [ -f "$install_dir/$entry" ]; } ||
        fail "expected a regular file at $install_dir/$entry"
done
for entry in plugins ${component_entries:+components} $component_entries; do
    [ ! -L "$install_dir/$entry" ] &&
        { [ ! -e "$install_dir/$entry" ] || [ -d "$install_dir/$entry" ]; } ||
        fail "expected a directory at $install_dir/$entry"
done
if [ -n "$component_entries" ]; then
    mkdir "$stage/new/components" "$stage/backup/components"
    for entry in $component_entries; do cp -R "$work/$entry" "$stage/new/$entry"; done
    for binary in $component_binaries; do
        component=${binary#fdc-}
        install -m 0755 "$work/components/$component/$binary" "$stage/new/$binary"
    done
    mkdir -p "$install_dir/components"
fi

# Publish only after every archive has passed verification and is staged on the
# destination filesystem. The executable rename replaces an existing file atomically.
for entry in $binary_entries; do
    if [ -f "$install_dir/$entry" ]; then
        cp -p "$install_dir/$entry" "$stage/backup/$entry"
    fi
done
publishing=1
for entry in plugins $component_entries; do
    if [ -d "$install_dir/$entry" ]; then
        mv "$install_dir/$entry" "$stage/backup/$entry"
    fi
    mv "$stage/new/$entry" "$install_dir/$entry"
done
for entry in $binary_entries; do
    mv -f "$stage/new/$entry" "$install_dir/$entry"
done
committed=1

printf 'Installed FDC in %s\n' "$install_dir"
case " $component_list " in
    *" host "*)
        if [ "$backends" != none ] && "$install_dir/fdc" host install-backends --help >/dev/null 2>&1; then
            printf 'Configuring backends (%s)...\n' "$backends"
            if ! "$install_dir/fdc" host install-backends --backends "$backends" \
                --release-url "$download"; then
                printf 'Backend installation did not complete; run: %s/fdc doctor --backends\n' \
                    "$install_dir" >&2
            fi
        fi
        ;;
esac
case ":${PATH:-}:" in
    *":$install_dir:"*) ;;
    *) printf 'Add this directory to PATH: %s\n' "$install_dir" ;;
esac
printf '%s\n' 'fdc --version' 'fdc integrations detect' 'fdc update --check'
