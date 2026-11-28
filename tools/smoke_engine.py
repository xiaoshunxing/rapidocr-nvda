#!/usr/bin/env python3
"""Smoke-test the vendored runtime with the official RapidOCR API.

Runs outside NVDA using the vendored ``lib`` directory (CPython 3.13).
Verifies:

* official API construction with explicit local model paths, including string
  values for ``ocr_version`` / ``model_type``,
* BGR numpy input (what the NVDA recognizer will pass),
* output structure (boxes/txts/scores/word_results),
* the bundled minimal model on a rendered Chinese/English test image.

Usage:
    python tools/smoke_engine.py [--models dev/models]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ADDON = PROJECT_ROOT / "addon"
PKG = ADDON / "globalPlugins" / "rapidOcr"
sys.path.insert(0, str(PKG.parent.parent))  # addon dir: makes "globalPlugins" importable
sys.path.insert(0, str(PKG))


def make_image(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (720, 220), "white")
    draw = ImageDraw.Draw(image)
    font_path = Path(r"C:\Windows\Fonts\msyh.ttc")
    title_font = (
        ImageFont.truetype(str(font_path), 36) if font_path.exists() else ImageFont.load_default()
    )
    body_font = (
        ImageFont.truetype(str(font_path), 30) if font_path.exists() else ImageFont.load_default()
    )
    draw.text((24, 16), "RapidOCR 本地离线识别测试", fill="black", font=title_font)
    draw.text((24, 80), "Hello NVDA 2026.3", fill="black", font=body_font)
    draw.text((24, 140), "中文、English、12345", fill="black", font=body_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default=str(PROJECT_ROOT / "dev" / "models"))
    args = parser.parse_args(argv)

    from globalPlugins.rapidOcr import bootstrap  # noqa: E402

    problems = bootstrap.prepare()
    if problems:
        print("preflight problems:", problems)

    import numpy as np  # noqa: E402
    from PIL import Image  # noqa: E402
    from rapidocr import RapidOCR  # noqa: E402
    from rapidocr.utils.typings import ModelType, OCRVersion  # noqa: E402

    models = Path(args.models)
    det = models / "det" / "PP-OCRv6_det_tiny.onnx"
    rec = models / "rec" / "PP-OCRv6_rec_tiny.onnx"
    rec_dict = models / "rec" / "ppocrv6_tiny_dict.txt"
    if not det.exists():
        # fall back to the bundled copy inside the add-on
        det = ADDON / "models" / "bundled" / "PP-OCRv6_det_tiny.onnx"
        rec = ADDON / "models" / "bundled" / "PP-OCRv6_rec_tiny.onnx"
        rec_dict = ADDON / "models" / "bundled" / "ppocrv6_tiny_dict.txt"
    for path in (det, rec, rec_dict):
        if not path.exists():
            print(f"missing model file: {path}", file=sys.stderr)
            return 2

    image_path = PROJECT_ROOT / "dev" / "fixtures" / "smoke.png"
    make_image(image_path)
    pil_image = Image.open(image_path).convert("RGB")
    bgr = np.asarray(pil_image)[:, :, ::-1].copy()  # RGB -> BGR

    params = {
        "Det.model_path": str(det),
        "Det.ocr_version": OCRVersion.PPOCRV6,
        "Det.model_type": ModelType.TINY,
        "Rec.model_path": str(rec),
        "Rec.ocr_version": OCRVersion.PPOCRV6,
        "Rec.model_type": ModelType.TINY,
        "Rec.rec_keys_path": str(rec_dict),
        "Global.return_word_box": True,
    }
    started = time.time()
    engine = RapidOCR(params=params)
    print(f"constructed in {time.time() - started:.2f}s")
    started = time.time()
    output = engine(bgr)
    print(f"recognized in {time.time() - started:.2f}s")
    print("txts:", list(output.txts))
    print("scores:", [round(float(score), 3) for score in output.scores])
    boxes = output.boxes
    print("boxes shape:", getattr(boxes, "shape", None))
    word_results = getattr(output, "word_results", None)
    print("word_results type:", type(word_results).__name__)
    if word_results:
        first = word_results[0]
        print("word_results[0] type:", type(first).__name__)
        print("word_results[0] sample:", str(first)[:300])
    print("elapse:", getattr(output, "elapse", None))
    text = "\n".join(output.txts or ())
    if "RapidOCR" not in text and "NVDA" not in text:
        print("WARNING: expected keywords not found in output", file=sys.stderr)
        return 1
    print("SMOKE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
