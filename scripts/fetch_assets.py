#!/usr/bin/env python3
"""Fetch the open-licensed fonts and upstream APKs required by FoldKit.

The repository intentionally does not commit fonts or APKs. Each artifact is
downloaded from a pinned upstream release and checked against the same SHA-256
that the app enforces at runtime. The optional Apple PingFang extraction is
never downloaded or redistributed by this script.
"""
from __future__ import annotations

import shutil
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from foldkit.actions import APPS  # noqa: E402
from foldkit.catalog import FONT_BY_ID, font_path, sha256_file  # noqa: E402
from foldkit.config import APK_DIR, CACHE_DIR  # noqa: E402

MTZ_RELEASE = "https://github.com/zhangswings/hyperos-font-mtz/releases/download/v1.0.0"
APK_RELEASE = {
    "shizuku": "https://github.com/rushiranpise/Shizuku-Next/releases/download/v14.0.48-next/shizuku-next.apk",
    "opendiy": "https://github.com/aonzey/OpenDIYFont/releases/download/v1.4.10/OpenDIYFont-v1.4.10-release.apk",
}

# The upstream MTZ files contain one font entry named fonts/Roboto-Regular.ttf.
# Both the archive and the extracted font are pinned.
FONT_ARCHIVES = {
    "lxgw": ("LXGWWenKai.mtz", "093deb3c8dee34a2ad286de1d104be812b3bffc5cda4021d3bbbf9fd9ae88b64"),
    "noto-sans": ("NotoSansSC.mtz", "2738b091f1d29d8484211d93d52c7cad58cc120a2f4bfadd073bacf69dcb8a1f"),
    "noto-serif": ("NotoSerifSC.mtz", "20b9bbb6e5eac2ad275b5a86500556e6a7485967bf4c4bf4b76b755857d82f0e"),
    "smiley": ("SmileySans.mtz", "5fe78923cdaeec9e1e7d1b3e88af383956effcdca8f31765f8616024da46ee16"),
    "zcool": ("ZCOOLKuaiLe.mtz", "a50d1187b81270a454360bac67a87814212356ba7ad3bc8d784e140b85e69c5c"),
}


def download(url: str, target: Path, expected: str, label: str) -> None:
    """Download to a temporary file, verify it, then move it into place."""
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".download")
    request = urllib.request.Request(url, headers={"User-Agent": "FoldKit-assets/1.0"})
    print(f"下载 {label} …")
    try:
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output, length=1024 * 1024)
        actual = sha256_file(temporary)
        if actual != expected:
            raise RuntimeError(f"{label} 校验失败：期望 {expected}，实际 {actual}")
        temporary.replace(target)
    except (OSError, urllib.error.URLError, RuntimeError) as exc:
        temporary.unlink(missing_ok=True)
        raise SystemExit(f"下载 {label} 失败：{exc}") from exc


def ensure_artifact(path: Path, url: str, expected: str, label: str) -> None:
    if path.is_file():
        if sha256_file(path) == expected:
            print(f"✓ {label}")
            return
        print(f"! {label} 本地文件校验失败，重新获取")
    download(url, path, expected, label)
    print(f"✓ {label}")


def extract_font(font_id: str, archive: Path) -> None:
    font = FONT_BY_ID[font_id]
    target = font_path(font_id)
    if target.is_file() and sha256_file(target) == font["sha256"]:
        print(f"✓ {font['name']}")
        return

    print(f"解出 {font['name']} …")
    temporary = target.with_name(target.name + ".extracting")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive) as bundle:
            entries = [name for name in bundle.namelist() if name.startswith("fonts/") and name.lower().endswith(".ttf")]
            if len(entries) != 1:
                raise RuntimeError(f"MTZ 中应有一个 TTF，实际找到 {len(entries)} 个")
            with bundle.open(entries[0]) as source, temporary.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
        actual = sha256_file(temporary)
        if actual != font["sha256"]:
            raise RuntimeError(f"TTF 校验失败：期望 {font['sha256']}，实际 {actual}")
        temporary.replace(target)
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError) as exc:
        temporary.unlink(missing_ok=True)
        raise SystemExit(f"解出 {font['name']} 失败：{exc}") from exc
    print(f"✓ {font['name']}")


def main() -> int:
    for font_id, (archive_name, archive_sha) in FONT_ARCHIVES.items():
        archive = CACHE_DIR / archive_name
        ensure_artifact(archive, f"{MTZ_RELEASE}/{archive_name}", archive_sha, archive_name)
        extract_font(font_id, archive)

    for app_id, url in APK_RELEASE.items():
        app = APPS[app_id]
        ensure_artifact(APK_DIR / app["file"], url, app["sha256"], app["name"])

    print()
    print("开放许可字体与手机端组件已就绪。")
    print("苹方 UI SC 不随仓库分发；如需启用，请先阅读 licenses/PingFangUI-VF-README.md，并在本地准备字体文件。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
