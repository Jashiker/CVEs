#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ASSETS=${QEMU_ASSETS:-$HERE/qemu_assets}
if [ ! -f "$ASSETS/manifest.json" ]; then
  echo "Set QEMU_ASSETS to a directory containing manifest.json, core-cpu1, Image, qemu.dtb, and rootfs-virt.cpio.gz" >&2
  exit 2
fi
if [ "$ASSETS" != "$HERE/qemu_assets" ]; then
  ln -sfn "$ASSETS" "$HERE/qemu_assets"
fi
exec python3 "$HERE/poc/poc.py"
