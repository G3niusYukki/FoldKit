#!/usr/bin/env python3
"""Generate the FoldKit application icon (macOS .icns) from scratch."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))  # type: ignore[return-value]


def render_master(size: int = 2048) -> Image.Image:
    """A dark squircle with a lime folded-screen mark and a coral spark."""
    scale = size / 2048
    def s(v: float) -> int:
        return round(v * scale)

    # Rounded tile with a soft diagonal gradient (lime -> cream).
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gradient = Image.new("RGB", (size, size), (0, 0, 0))
    gp = gradient.load()
    start, end = (232, 247, 173), (186, 235, 112)
    for y in range(size):
        for x in range(size):
            t = min(1.0, max(0.0, (x + y) / (2 * size)))
            gp[x, y] = lerp(start, end, t)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([s(70), s(70), s(1978), s(1978)], radius=s(452), fill=255)
    tile.paste(gradient, (0, 0), mask)

    # Subtle inner glow at the top edge.
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [s(70), s(70), s(1978), s(1978)], radius=s(452), outline=(255, 255, 255, 125), width=s(14)
    )
    tile = Image.alpha_composite(tile, glow)
    shadow_mask = mask.filter(ImageFilter.GaussianBlur(s(46)))
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # Drop shadow behind the tile.
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 120), (0, s(58)), shadow_mask)
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(s(30))))
    canvas = Image.alpha_composite(canvas, tile)

    draw = ImageDraw.Draw(canvas)
    dark = (15, 21, 12, 255)

    # Folded F mark: two rounded vertical panels, slightly overlapping.
    draw.rounded_rectangle([s(460), s(498), s(760), s(1550)], radius=s(132), fill=dark)
    draw.rounded_rectangle([s(848), s(498), s(1148), s(1550)], radius=s(132), fill=dark)

    # A fold seam cut in lime.
    draw.line([(s(805), s(572)), (s(805), s(1472))], fill=(255, 244, 207, 150), width=s(22))

    # Top bar of the F crosses both panels, like a folded hinge.
    draw.rounded_rectangle([s(460), s(498), s(1582), s(742)], radius=s(122), fill=dark)
    # Coral spark: "the tweak".
    draw.rounded_rectangle([s(1338), s(1020), s(1596), s(1278)], radius=s(94), fill=(255, 111, 80, 255))
    draw.ellipse([s(1398), s(1078), s(1448), s(1128)], fill=(255, 232, 196, 255))

    return canvas.resize((1024, 1024), Image.LANCZOS)


def main() -> int:
    icon_dir = ROOT / "assets"
    icon_dir.mkdir(exist_ok=True)
    master = render_master()
    master.save(icon_dir / "FoldKit-1024.png")

    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "FoldKit.iconset"
        iconset.mkdir()
        for px, name in [
            (16, "icon_16x16.png"), (32, "icon_16x16@2x.png"),
            (32, "icon_32x32.png"), (64, "icon_32x32@2x.png"),
            (128, "icon_128x128.png"), (256, "icon_128x128@2x.png"),
            (256, "icon_256x256.png"), (512, "icon_256x256@2x.png"),
            (512, "icon_512x512.png"), (1024, "icon_512x512@2x.png"),
        ]:
            master.resize((px, px), Image.LANCZOS).save(iconset / name)
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icon_dir / "FoldKit.icns")], check=True)
    print(f"Created {icon_dir / 'FoldKit.icns'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
