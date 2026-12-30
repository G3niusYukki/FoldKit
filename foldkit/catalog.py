from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .config import FONT_DIR

MTZ_PACK_URL = "https://github.com/zhangswings/hyperos-font-mtz"

FONTS: list[dict[str, Any]] = [
    {
        "id": "pingfang",
        "name": "苹方 UI SC",
        "family": "PingFang UI SC",
        "roman": "PingFang UI · Variable",
        "filename": "PingFangUI-SC-VF.ttf",
        "preview": "pingfang.png",
        "accent": "#b9c0ff",
        "tags": ["苹果风格", "可变字重", "个人测试"],
        "tier": "experimental",
        "style": "VF · 默认 Medium",
        "weight": "wght 100–900 · wdth 80–120",
        "weight_values": [100, 200, 300, 400, 500, 600, 700, 800, 900],
        "glyphs": 47098,
        "size_label": "65 MB",
        "source": "PingFangUI-VF",
        "source_url": "https://github.com/ACT-02/PingFangUI-VF",
        "license": "Apple 专有 · 仅个人研究",
        "license_label": "个人测试 · 请勿再分发",
        "license_file": "PingFangUI-VF-README.md",
        "sha256": "c08bcd80b71bdf0855c06c9c32f8b74c4c55187f0f0545dbcab3b157b70281a7",
        "mtz": None,
        "desc": "还原 iOS 的苹方观感。简体中文字面、47,098 个字形，文件保留了 wght 100–900 和 wdth 80–120 两个可变轴。",
        "note": "字库保留 wght / wdth 两条可变轴，但 OpenDIYFont 默认写入的元数据不声明字重，系统只会使用默认 Medium。真机验证：导入应用后点「启用多字重」，再按指引在主题页应用，系统的粗细滑块即可从细调到粗。上游说明该系统字体由私有格式经系统 API 重建，西文字形不建议作为主字体；仅限学习研究、禁止商用。",
    },
    {
        "id": "lxgw",
        "name": "霞鹜文楷",
        "family": "LXGW WenKai",
        "roman": "LXGW WenKai",
        "filename": "LXGWWenKai.ttf",
        "preview": "lxgw.png",
        "accent": "#8ed1b2",
        "tags": ["手写感", "免费开源"],
        "tier": "free",
        "style": "静态 · Regular",
        "weight": "Regular",
        "glyphs": 47336,
        "size_label": "24.7 MB",
        "source": "霞鹜文楷",
        "source_url": "https://github.com/lxgw/LxgwWenKai",
        "license": "SIL Open Font License 1.1",
        "license_label": "OFL 1.1 · 可自由使用",
        "license_file": "OFL-LXGW-WenKai.txt",
        "sha256": "2d73eea94ad808999d90c0000c239a84a33b09d4bc6ab6c5b8bbf1eda8a7fc8b",
        "mtz": "LXGWWenKai.mtz",
        "desc": "温润的楷书骨架，带一点手写呼吸感。适合把系统界面变得有温度，长时间阅读也不累。",
        "note": "静态字体，没有可变轴。字形覆盖广，适合日常作为系统字体。",
    },
    {
        "id": "noto-sans",
        "name": "Noto Sans SC",
        "family": "Noto Sans SC",
        "roman": "Noto Sans SC",
        "filename": "NotoSansSC.ttf",
        "preview": "notosans.png",
        "accent": "#ffc66d",
        "tags": ["现代", "免费开源", "可变字重"],
        "tier": "variable",
        "style": "VF · 默认 Thin 100",
        "weight": "wght 100–900",
        "weight_values": [100, 300, 350, 400, 500, 700, 900],
        "glyphs": 31036,
        "size_label": "16.9 MB",
        "source": "Noto Sans SC · MTZ",
        "source_url": MTZ_PACK_URL,
        "license": "SIL Open Font License 1.1",
        "license_label": "OFL 1.1 · 可自由使用",
        "license_file": "OFL-NotoSansSC.txt",
        "sha256": "d68bafcb48a2707749396aa12bbbd833cb70401f3a9a689fd2902c7e0d295964",
        "mtz": "NotoSansSC.mtz",
        "desc": "中性、可靠的现代无衬线字体，Google 出品。不过这份 MTZ 提取文件的默认字重是 100（极细），直接应用可能整体偏细。",
        "note": "文件带 wght 100–900 轴，默认实例是极细的 Thin 100。直接应用不会自动启用粗细调节；导入应用后可点「启用多字重」，FoldKit 会写入这款字体文件实际提供的 7 个字重，再在主题页点一次应用。该补丁已在苹方上验证，这款 Noto 字体尚未真机验证。",
    },
    {
        "id": "noto-serif",
        "name": "思源宋体",
        "family": "Noto Serif SC",
        "roman": "Noto Serif SC",
        "filename": "NotoSerifSC.ttf",
        "preview": "notoserif.png",
        "accent": "#f5a08a",
        "tags": ["书卷气", "免费开源", "可变字重"],
        "tier": "variable",
        "style": "VF · 默认 ExtraLight 200",
        "weight": "wght 200–900",
        "weight_values": [200, 300, 400, 500, 600, 700, 900],
        "glyphs": 31058,
        "size_label": "24.0 MB",
        "source": "Noto Serif SC · MTZ",
        "source_url": MTZ_PACK_URL,
        "license": "SIL Open Font License 1.1",
        "license_label": "OFL 1.1 · 可自由使用",
        "license_file": "OFL-NotoSerifSC.txt",
        "sha256": "5326cfb097e3ab26fcb39329752b5c0a439bf8d5c4649520e4b492939c352a09",
        "mtz": "NotoSerifSC.mtz",
        "desc": "横细竖粗的宋体笔意，自带书卷气。默认实例为 200（ExtraLight），适合喜欢清瘦质感的人，但小字会显得淡。",
        "note": "默认实例为 ExtraLight 200，直接应用整体偏细。导入应用后可点「启用多字重」，FoldKit 会写入这款字体文件实际提供的 7 个字重，再在主题页点一次应用。该补丁已在苹方上验证，这款思源宋体尚未真机验证。",
    },
    {
        "id": "smiley",
        "name": "得意黑",
        "family": "Smiley Sans Oblique",
        "roman": "Smiley Sans",
        "filename": "SmileySans.ttf",
        "preview": "smiley.png",
        "accent": "#ab9cff",
        "tags": ["潮流", "免费开源", "风格化"],
        "tier": "experimental",
        "style": "静态 · Regular Italic",
        "weight": "Regular",
        "glyphs": 9497,
        "size_label": "2.6 MB",
        "source": "Smiley Sans",
        "source_url": "https://github.com/atelier-anchor/smiley-sans",
        "license": "SIL Open Font License 1.1",
        "license_label": "OFL 1.1 · 可自由使用",
        "license_file": "OFL-SmileySans.txt",
        "sha256": "b447d7e781f08bc95c4c9f23ba71ed2b8ebb639aa7184485c71c4ca5afcd25c4",
        "mtz": "SmileySans.mtz",
        "desc": "斜体、窄长的潮流黑体，海报感拉满。9,497 个字形，适合尝鲜，不建议作为看重可读性的日常字体。",
        "note": "风格化字体，部分生僻字可能回退到系统字体；长文本可读性有限。",
    },
    {
        "id": "zcool",
        "name": "站酷快乐体",
        "family": "ZCOOL KuaiLe",
        "roman": "ZCOOL KuaiLe",
        "filename": "ZCOOLKuaiLe.ttf",
        "preview": "zcool.png",
        "accent": "#ff9fc7",
        "tags": ["可爱", "免费开源", "风格化"],
        "tier": "experimental",
        "style": "静态 · Regular",
        "weight": "Regular",
        "glyphs": 7055,
        "size_label": "1.5 MB",
        "source": "ZCOOL KuaiLe",
        "source_url": "https://github.com/googlefonts/zcool-kuaile",
        "license": "SIL Open Font License 1.1",
        "license_label": "OFL 1.1 · 可自由使用",
        "license_file": "OFL-ZCOOLKuaiLe.txt",
        "sha256": "812a6fc1fe54b6d73a419245c32dfeba8aa33104d5be90d1cf6af082007cb71d",
        "mtz": "ZCOOLKuaiLe.mtz",
        "desc": "圆滚滚、跳脱的字形，带明显手绘气息。7,055 个字形玩趣十足，日常使用请留意可读性。",
        "note": "风格化字体，生僻字覆盖较少；更换后部分文字可能出现字体回退。",
    },
]

FONT_BY_ID = {font["id"]: font for font in FONTS}


def font_path(font_id: str) -> Path:
    return FONT_DIR / FONT_BY_ID[font_id]["filename"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def public_fonts() -> list[dict[str, Any]]:
    """Catalog data that is safe to show in the local UI."""
    result: list[dict[str, Any]] = []
    for raw in FONTS:
        item = {key: value for key, value in raw.items() if key != "sha256"}
        path = FONT_DIR / raw["filename"]
        item["ready"] = path.is_file()
        item["file_size"] = path.stat().st_size if path.is_file() else 0
        item["preview_url"] = f"/assets/previews/{raw['preview']}"
        item["download_url"] = f"/api/fonts/{raw['id']}/download"
        item["license_url"] = f"/api/fonts/{raw['id']}/license"
        result.append(item)
    return result
