#!/usr/bin/env python3
"""Verify the official dsh badge on public Markdown pages and manuals."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MARKDOWN_BADGE = (
    "[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)]"
    "(https://github.com/deepseek-ai/deepseek-harness)"
)
MANUAL_BADGE = (
    "[![powered by dsh](../dsh-badge.png)](https://github.com/deepseek-ai/deepseek-harness)"
)
BADGE_PNG = PROJECT_ROOT / "src" / "doc" / "dsh-badge.png"
ROOT_PAGES = (
    "README.md",
    "CHANGELOG.md",
    "NOTICE.md",
    "AI-DISCLOSURE.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
)


def markdown_pages() -> list[Path]:
    pages = [PROJECT_ROOT / name for name in ROOT_PAGES]
    docs = PROJECT_ROOT / "docs"
    pages += sorted(docs.rglob("*.md")) if docs.is_dir() else []
    pages.append(PROJECT_ROOT / "src" / "models" / "bundled" / "README.md")
    return [page for page in pages if page.is_file()]


def manual_pages() -> list[Path]:
    return sorted((PROJECT_ROOT / "src" / "doc").glob("*/readme.md"))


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
    for page in markdown_pages():
        tail = "\n".join(page.read_text(encoding="utf-8").rstrip().splitlines()[-6:])
        if MARKDOWN_BADGE not in tail:
            errors.append(f"{page.relative_to(PROJECT_ROOT)}: missing Markdown dsh badge")
    for page in manual_pages():
        tail = "\n".join(page.read_text(encoding="utf-8").rstrip().splitlines()[-6:])
        if MANUAL_BADGE not in tail:
            errors.append(f"{page.relative_to(PROJECT_ROOT)}: missing manual PNG dsh badge")
    if not BADGE_PNG.is_file():
        errors.append("src/doc/dsh-badge.png is missing")
    elif png_size(BADGE_PNG) != (121, 20):
        errors.append(f"src/doc/dsh-badge.png must be 121x20, got {png_size(BADGE_PNG)}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"badge check passed: {len(markdown_pages())} Markdown, {len(manual_pages())} manuals")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
