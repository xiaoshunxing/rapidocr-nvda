#!/usr/bin/env python3
"""Generate the add-on help pages from ``src/doc/<lang>/readme.md``.

The generated HTML is written into a build staging directory, so the source
tree stays Markdown-only. Manuals use the local ``../dsh-badge.png`` badge;
the PNG is copied next to the generated pages.
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

import markdown

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOC_SRC = PROJECT_ROOT / "src" / "doc"
BADGE_PNG = DOC_SRC / "dsh-badge.png"
REPO = "https://github.com/xiaoshunxing/rapidocr-nvda"

TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ font-family: "Segoe UI", system-ui, sans-serif; line-height: 1.6;
         max-width: 52rem; margin: 2rem auto; padding: 0 1rem; color: #1b1b1b; }}
  a {{ color: #1450a3; }}
  code, pre {{ background: #f4f4f4; border-radius: 4px; }}
  code {{ padding: 0.1rem 0.3rem; }}
  pre {{ padding: 0.8rem; overflow-x: auto; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #ccc; padding: 0.35rem 0.5rem; }}
</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def rewrite_links(text: str, language: str) -> str:
    def replace(match: re.Match) -> str:
        target = match.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            return match.group(0)
        if target.startswith("../"):
            repo_path = f"docs/{target[3:]}"
        else:
            repo_path = f"docs/{language}/{target}"
        return f"]({REPO}/blob/main/{repo_path})"

    return re.sub(r"\]\(([^)]+\.md)\)", replace, text)


def render(source: Path, language: str) -> str:
    text = source.read_text(encoding="utf-8")
    text = rewrite_links(text, language)
    first_heading = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")), "rapidOcr"
    )
    body = markdown.Markdown(extensions=["extra", "sane_lists"]).convert(text)
    return TEMPLATE.format(
        lang="zh-CN" if language == "zh_CN" else "en", title=first_heading, body=body
    )


def build(output_root: Path) -> int:
    if not BADGE_PNG.is_file():
        raise SystemExit(f"missing badge asset: {BADGE_PNG}")
    output_root = Path(output_root)
    for language in ("en", "zh_CN"):
        source = DOC_SRC / language / "readme.md"
        if not source.is_file():
            raise SystemExit(f"missing documentation source: {source}")
        target_dir = output_root / "doc" / language
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "readme.html").write_text(render(source, language), encoding="utf-8")
        print(f"wrote {target_dir / 'readme.html'}")
    assets = output_root / "doc"
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BADGE_PNG, assets / "dsh-badge.png")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(PROJECT_ROOT / "build" / "doc"))
    args = parser.parse_args(argv)
    return build(Path(args.output))


if __name__ == "__main__":
    raise SystemExit(main())
