#!/usr/bin/env python3
"""Build the local font preview cards. Requires Pillow (development-only)."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from foldkit.catalog import FONTS, font_path  # noqa: E402

WEIGHTS = {"pingfang": (600, 100), "noto-sans": (500,), "noto-serif": (500,)}
OUT = ROOT / "web" / "previews"
BG = "#f3f0e8"
INK = "#18221d"
MUTED = "#5c665e"


def build(font_meta: dict, out_dir: Path) -> Path:
    image = Image.new("RGB", (1200, 300), BG)
    draw = ImageDraw.Draw(image)
    font_path_obj = font_path(font_meta["id"])
    title_font = ImageFont.truetype(str(font_path_obj), 88)
    small_font = ImageFont.truetype(str(font_path_obj), 28)
    variations = WEIGHTS.get(font_meta["id"])
    if variations:
        title_font.set_variation_by_axes(list(variations))
        axes = small_font.get_variation_axes()
        small_axes = []
        for index, axis in enumerate(axes):
            small_axes.append(variations[index] if index < len(variations) else axis["default"])
        small_font.set_variation_by_axes(small_axes)
    draw.rounded_rectangle((50, 67, 62, 167), radius=6, fill=font_meta["accent"])
    draw.text((88, 53), "山海之间，自在开合。", font=title_font, fill=INK)
    label = f"{font_meta['roman']}   ·   {font_meta['name']}"
    draw.text((89, 220), label, font=small_font, fill=MUTED)
    out = out_dir / font_meta["preview"]
    image.save(out, "PNG", optimize=True)
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for font in FONTS:
        if font["id"] == "pingfang" and not font_path("pingfang").is_file():
            print("skip optional font without local TTF: pingfang (keeping placeholder preview)")
            continue
        path = build(font, OUT)
        print(f"preview -> {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
