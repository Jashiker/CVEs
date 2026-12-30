#!/usr/bin/env bash
set -euo pipefail

export GIT_TERMINAL_PROMPT=0

DEST="${1:-/opt/cfs}"
REPO="${CFS_REPO:-https://github.com/nasa/cFS.git}"
ARCHIVE_URL="${CFS_SOURCE_ARCHIVE_URL:-}"
ARCHIVE_SHA256="${CFS_SOURCE_ARCHIVE_SHA256:-}"
TAG="v7.0.0"
EXPECTED_BUNDLE_COMMIT="b4ec679b2fd9d825610515ceb186cbfa80c60cfc"

if [[ -z "$DEST" || "$DEST" == "/" ]]; then
    echo "refusing invalid DEST: $DEST" >&2
    exit 1
fi

clone_cfs() {
    local attempt
    for attempt in 1 2 3; do
        if git -c http.version=HTTP/1.1 clone --depth 1 --branch "$TAG" "$REPO" "$DEST"; then
            return 0
        fi
        rm -rf "$DEST"
        sleep $((attempt * 3))
    done
    return 1
}

if [[ -n "$ARCHIVE_URL" ]]; then
    rm -rf "$DEST"
    mkdir -p "$DEST"
    archive="/tmp/chaosark-cfs-source.tar.gz"
    python3 - "$ARCHIVE_URL" "$archive" <<'PY'
import sys
import urllib.request
urllib.request.urlretrieve(sys.argv[1], sys.argv[2])
PY
    if [[ -n "$ARCHIVE_SHA256" ]]; then
        echo "$ARCHIVE_SHA256  $archive" | sha256sum -c -
    fi
    tar -xzf "$archive" -C "$DEST" --strip-components=1
    rm -f "$archive"
    [[ -d "$DEST/.git" ]] || { echo "archive does not contain cFS git metadata" >&2; exit 1; }
    git config --global --add safe.directory '*'
elif [[ ! -d "$DEST/.git" ]]; then
    mkdir -p "$(dirname "$DEST")"
    clone_cfs
else
    git -C "$DEST" fetch --depth 1 origin "refs/tags/$TAG:refs/tags/$TAG"
    git -C "$DEST" checkout --detach "$TAG"
fi

git -C "$DEST" submodule sync --recursive
if [[ -z "$ARCHIVE_URL" ]]; then
    submodules_ok=0
    for attempt in 1 2 3; do
        if git -C "$DEST" -c http.version=HTTP/1.1 submodule update --init --recursive --depth 1 --jobs 4; then
            submodules_ok=1
            break
        fi
        sleep $((attempt * 3))
    done
    [[ "$submodules_ok" -eq 1 ]]
fi

verify_commit() {
    local path="$1"
    local expected="$2"
    local actual
    actual="$(git -C "$DEST/$path" rev-parse HEAD)"
    if [[ "$actual" != "$expected" ]]; then
        echo "unexpected $path commit: $actual (expected $expected)" >&2
        exit 1
    fi
}

actual_bundle="$(git -C "$DEST" rev-parse HEAD)"
if [[ "$actual_bundle" != "$EXPECTED_BUNDLE_COMMIT" ]]; then
    echo "unexpected cFS bundle commit: $actual_bundle (expected $EXPECTED_BUNDLE_COMMIT)" >&2
    exit 1
fi

verify_commit cfe 215e2243735c2e2465fcf8629c29af5ba22d4d33
verify_commit apps/ci_lab 21868fb7bc250497d4691580515e7dcf53d595b4
verify_commit apps/sample_app 068f75639c84788db396b1568a5cb65d13f792a3
verify_commit apps/sch_lab c8396121e5ca6c76f7a1aba70b054e12af407cde
verify_commit apps/to_lab e9893d43ef5b4ad303cbdf5bc1f095f5e4419f33
verify_commit libs/sample_lib beb74d4233232ae0e81321947f2a74d9dfa287b8
verify_commit osal 24c864161a7ab2d6ffbd1e0bc2f75df5f1c43057
verify_commit psp 623fc3e5c6aa87ec468c643372b263193af1e4aa
verify_commit tools/cFS-GroundSystem 2e004a6fba134c586f240f2c787605a6488af327
verify_commit tools/elf2cfetbl da72f6160d7a9da5d1895135d1ce3adf20b84ae4
verify_commit tools/tblCRCTool 5d56ef0709451f30a17c430f5cad6fb0e986a388

cd "$DEST"
cp cfe/cmake/Makefile.sample Makefile
rm -rf sample_defs build-native
cp -r cfe/cmake/sample_defs sample_defs

make SIMULATION=native O=build-native prep
jobs="${JOBS:-$(getconf _NPROCESSORS_ONLN)}"
make -j"$jobs" O=build-native install

test -x "$DEST/build-native/exe/cpu1/core-cpu1"
echo "built nasa/cFS $TAG at $DEST/build-native"