#!/bin/bash
# Double-clicking this file opens the standalone app if present.
# Without a built app, it falls back to a browser UI backed by the local server.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [[ -d "$ROOT/FoldKit.app" ]]; then
  exec open "$ROOT/FoldKit.app"
fi

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "还没准备好运行环境，请先运行 ./setup.sh" >&2
  read -r -p "按回车退出…" _ || true
  exit 1
fi

exec "$ROOT/.venv/bin/python" -m foldkit.server --open
