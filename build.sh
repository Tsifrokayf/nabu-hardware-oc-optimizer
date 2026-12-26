#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
MOD_DIR="$ROOT/hw-optimizer-module"
VERSION="$(grep '^version=' "$MOD_DIR/module.prop" | cut -d= -f2)"
OUT_DIR="$ROOT/dist"
OUT_ZIP="$OUT_DIR/nabu-hw-optimizer-${VERSION}.zip"

mkdir -p "$OUT_DIR"
rm -f "$OUT_ZIP"

(
  cd "$MOD_DIR"
  zip -r9 "$OUT_ZIP" \
    META-INF \
    module.prop \
    customize.sh \
    service.sh \
    system.prop \
    -x '*.DS_Store'
)

echo "Built: $OUT_ZIP"
ls -lh "$OUT_ZIP"
