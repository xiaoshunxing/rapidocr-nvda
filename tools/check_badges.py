#!/usr/bin/env python3
"""Verify the official dsh badge on every public Markdown page."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BADGE = (
    "[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)]"
    "(https://github.com/deepseek-ai/deepseek-harness)"
)
BADGE_PNG = PROJECT_ROOT / "docs" / "assets" / "dsh-badge.png"
ROOT_PAGES = (
    "README.md",
    "README.zh-CN.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
)


def public_pages() -> list[Path]:
    pages = [PROJECT_ROOT / name for name in ROOT_PAGES]
    pages += sorted((PROJECT_ROOT / "docs" / "en").glob("*.md"))
    pages += sorted((PROJECT_ROOT / "docs" / "zh-CN").glob("*.md"))
    pages.append(PROJECT_ROOT / "addon" / "models" / "bundled" / "README.md")
    return [page for page in pages if page.is_file()]


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:24]
    except OSError:
        return None
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def main() -> int:
    errors: list[str] = []
    for page in public_pages():
        text = page.read_text(encoding="utf-8").rstrip()
        tail = "\n".join(text.splitlines()[-6:])
        if BADGE not in tail:
            errors.append(f"{page.relative_to(PROJECT_ROOT)}: missing dsh badge at the end")
    if not BADGE_PNG.is_file():
        errors.append("docs/assets/dsh-badge.png is missing")
    else:
        size = png_size(BADGE_PNG)
        if size != (121, 20):
            errors.append(f"docs/assets/dsh-badge.png must be 121x20, got {size}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"badge check passed: {len(public_pages())} public pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
