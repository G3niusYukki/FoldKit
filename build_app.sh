#!/bin/bash
# Build FoldKit.app from native/main.swift. Run from anywhere: ./build_app.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
APP="$ROOT/FoldKit.app"
SRC="$ROOT/native/main.swift"

cd "$ROOT"
if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "缺少 .venv；请先运行 ./setup.sh（或按 README 创建虚拟环境）。" >&2
  exit 1
fi

if [[ ! -f "$ROOT/assets/FoldKit.icns" ]]; then
  "$ROOT/.venv/bin/python" "$ROOT/scripts/make_icon.py"
fi

echo "▸ Compiling FoldKit.app…"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
swiftc -O -swift-version 5 -framework AppKit -framework WebKit "$SRC" -o "$APP/Contents/MacOS/FoldKit"
cp "$ROOT/native/Info.plist" "$APP/Contents/Info.plist"
cp "$ROOT/assets/FoldKit.icns" "$APP/Contents/Resources/FoldKit.icns"
/usr/bin/codesign --force --sign - "$APP" >/dev/null
echo "✓ Built $APP"
