#!/usr/bin/env bash
set -euo pipefail

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
IMAGE="${IMAGE:-chaosark-cfs7-evs-context-p001}"

if [[ "${1:-}" == "--local" ]]; then
    shift
    : "${CFS_BUILD_DIR:?set CFS_BUILD_DIR to an upstream nasa/cFS v7.0.0 build-native directory}"
    exec python3 "$HERE/poc/poc.py" --cfs-build-dir "$CFS_BUILD_DIR" "$@"
fi

build_args=()
if [[ -n "${CFS_SOURCE_ARCHIVE_URL:-}" ]]; then
    build_args+=(--build-arg "CFS_SOURCE_ARCHIVE_URL=$CFS_SOURCE_ARCHIVE_URL")
fi
if [[ -n "${CFS_SOURCE_ARCHIVE_SHA256:-}" ]]; then
    build_args+=(--build-arg "CFS_SOURCE_ARCHIVE_SHA256=$CFS_SOURCE_ARCHIVE_SHA256")
fi

docker build "${build_args[@]}" -t "$IMAGE" "$HERE"
exec docker run --rm --init --sysctl fs.mqueue.msg_max=128 "$IMAGE" "$@"
