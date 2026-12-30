#!/bin/bash
# First-time setup for running FoldKit from source. Uses only local tools.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "▸ Creating Python virtual environment…"
  if ! command -v python3 >/dev/null 2>&1; then
    echo "找不到 python3。请先安装 Python 3.11 或更高版本。" >&2
    exit 1
  fi
  python3 -m venv .venv
fi

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "虚拟环境创建失败。" >&2
  exit 1
fi

"$ROOT/.venv/bin/python" -m pip install --disable-pip-version-check --quiet -r "$ROOT/requirements.txt"
echo "✓ Python 环境已就绪：$(.venv/bin/python --version)"

echo "▸ 准备开放许可字体与上游组件包…"
"$ROOT/.venv/bin/python" "$ROOT/scripts/fetch_assets.py"

if [[ "$(uname -s)" == "Darwin" ]] && command -v swiftc >/dev/null 2>&1; then
  ./build_app.sh
else
  echo "提示：未找到 swiftc 或不在 macOS，跳过 FoldKit.app 的本地编译；可运行 ./FoldKit.command。"
fi

echo
echo "就绪。双击 FoldKit.app，或运行 ./FoldKit.command。"
