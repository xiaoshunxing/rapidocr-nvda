#!/usr/bin/env python3
"""Generate OCR test fixtures into ``dev/fixtures`` (development only).

Uses the vendored Pillow (same version as the add-on ships) and a system CJK
font, so the fixtures exercise the exact runtime stack.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ADDON = PROJECT_ROOT / "src"
LIB = ADDON / "globalPlugins" / "rapidOcr" / "lib"
OUT = PROJECT_ROOT / "dev" / "fixtures"

if LIB.is_dir():
    sys.path.insert(0, str(LIB))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

WINDIR = Path(os.environ.get("WINDIR", r"C:\Windows"))
FONT_CANDIDATES = [
    WINDIR / "Fonts" / "msyh.ttc",
    WINDIR / "Fonts" / "simhei.ttf",
    WINDIR / "Fonts" / "arial.ttf",
]


def load_font(size: int):
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                continue
    return ImageFont.load_default()


def make_mixed() -> Image.Image:
    image = Image.new("RGB", (720, 220), "white")
    draw = ImageDraw.Draw(image)
    draw.text((24, 16), "RapidOCR 本地离线识别测试", fill="black", font=load_font(36))
    draw.text((24, 80), "Hello NVDA 2026.3", fill="black", font=load_font(30))
    draw.text((24, 140), "中文、English、12345", fill="black", font=load_font(30))
    return image


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []

    mixed = make_mixed()
    mixed.save(OUT / "mixed.png")
    manifest.append(
        {"name": "mixed.png", "expected": ["RapidOCR", "NVDA", "12345"], "kind": "mixed"}
    )

    rotated = mixed.rotate(180)
    rotated.save(OUT / "rotated.png")
    manifest.append({"name": "rotated.png", "expected": ["RapidOCR", "NVDA"], "kind": "rotated"})

    # tiny crop: a single character, low resolution (tests upscaling path)
    small = mixed.crop((24, 16, 64, 36))
    small.save(OUT / "small.png")
    manifest.append({"name": "small.png", "expected": ["Rapid"], "kind": "small"})

    large = Image.new("RGB", (3840, 2160), "white")
    draw = ImageDraw.Draw(large)
    font = load_font(64)
    for row in range(6):
        draw.text(
            (120, 120 + row * 300),
            f"Line {row + 1}: RapidOCR large screenshot test",
            fill="black",
            font=font,
        )
    large.save(OUT / "large.png")
    manifest.append({"name": "large.png", "expected": ["Line 1", "RapidOCR"], "kind": "large"})

    mixed.convert("L").save(OUT / "gray.png")
    manifest.append({"name": "gray.png", "expected": ["RapidOCR"], "kind": "grayscale"})

    rgba = mixed.convert("RGBA")
    rgba.save(OUT / "transparent.png")
    manifest.append({"name": "transparent.png", "expected": ["RapidOCR"], "kind": "rgba"})

    mixed.save(OUT / "photo.jpg", quality=85)
    manifest.append({"name": "photo.jpg", "expected": ["RapidOCR"], "kind": "jpeg"})

    mixed.save(OUT / "中文文件名.png")
    manifest.append({"name": "中文文件名.png", "expected": ["RapidOCR"], "kind": "unicode-path"})

    blank = Image.new("RGB", (400, 200), "white")
    blank.save(OUT / "blank.png")
    manifest.append({"name": "blank.png", "expected": [], "kind": "blank"})

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(manifest)} fixtures to {OUT}")
    for item in manifest:
        print(f"  {item['name']:<20} {item['kind']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
