from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"
CACHE_DIR = PROJECT_ROOT / "cache"
FONT_DIR = CACHE_DIR / "fonts"
APK_DIR = CACHE_DIR / "apks"
LICENSE_DIR = PROJECT_ROOT / "licenses"
RUNTIME_DIR = PROJECT_ROOT / "runtime"

DEFAULT_PORT = 5188
APP_ID = "local.foldkit"
APP_NAME = "FoldKit"

ADB_CANDIDATES = (
    Path.home() / "Library/Android/sdk/platform-tools/adb",
    Path("/opt/homebrew/bin/adb"),
    Path("/usr/local/bin/adb"),
)

SHIZUKU_PACKAGE = "moe.shizuku.privileged.api"
OPENDIY_PACKAGE = "com.opendiyfont.app"
THEMETOOL_PACKAGE = "mtz.hyper.themetool"
THEME_MANAGER_PACKAGE = "com.android.thememanager"


def find_adb() -> Path | None:
    override = os.environ.get("ADB_PATH")
    if override and Path(override).is_file():
        return Path(override)
    for candidate in ADB_CANDIDATES:
        if candidate.is_file():
            return candidate
    from shutil import which

    found = which("adb")
    return Path(found) if found else None


def ensure_runtime_dir() -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    return RUNTIME_DIR
