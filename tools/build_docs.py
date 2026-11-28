#!/usr/bin/env python3
"""Generate the add-on help pages from the Markdown sources.

The generated pages live in the build staging directory only; ``addon/doc`` is
not committed. Each page ends with the official dsh badge, using the local PNG
copy so that the help works offline.
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

import markdown

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS = PROJECT_ROOT / "docs"
BADGE_PNG = DOCS / "assets" / "dsh-badge.png"
BADGE_MARKDOWN = (
    "[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)]"
    "(https://github.com/deepseek-ai/deepseek-harness)"
)
REPO = "https://github.com/xiaoshunxing/rapidocr-nvda"
BADGE_HTML = (
    '<footer class="dsh-badge">'
    '<a href="https://github.com/deepseek-ai/deepseek-harness">'
    '<img src="../assets/dsh-badge.png" width="121" height="20" alt="powered by dsh">'
    "</a></footer>"
)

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
  .dsh-badge {{ margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid #ddd; text-align: center; }}
  .dsh-badge img {{ border: 0; }}
</style>
</head>
<body>
<main>
{body}
</main>
{badge}
</body>
</html>
"""


def rewrite_links(text: str, language: str) -> str:
    def replace(match: re.Match) -> str:
        target = match.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            return match.group(0)
        if target.startswith("../en/"):
            repo_path = f"docs/en/{target[len('../en/') :]}"
        elif target.startswith("../zh-CN/"):
            repo_path = f"docs/zh-CN/{target[len('../zh-CN/') :]}"
        elif target.startswith("../"):
            repo_path = f"docs/{target[3:]}"
        else:
            repo_path = f"docs/{language}/{target}"
        return f"]({REPO}/blob/main/{repo_path})"

    return re.sub(r"\]\(([^)]+\.md)\)", replace, text)


def render(source: Path, language: str) -> str:
    text = source.read_text(encoding="utf-8")
    text = text.replace(BADGE_MARKDOWN, "")
    text = rewrite_links(text, language)
    first_heading = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")), "rapidOcr"
    )
    body = markdown.Markdown(extensions=["extra", "sane_lists"]).convert(text)
    return TEMPLATE.format(
        lang="zh-CN" if language == "zh_CN" else "en",
        title=first_heading,
        body=body,
        badge=BADGE_HTML,
    )


def build(output_root: Path) -> int:
    if not BADGE_PNG.is_file():
        raise SystemExit(f"missing badge asset: {BADGE_PNG}")
    output_root = Path(output_root)
    for language, source_name in (("en", "en"), ("zh_CN", "zh-CN")):
        source = DOCS / source_name / "readme.md"
        if not source.is_file():
            raise SystemExit(f"missing documentation source: {source}")
        target_dir = output_root / "doc" / language
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "readme.html").write_text(render(source, source_name), encoding="utf-8")
        print(f"wrote {target_dir / 'readme.html'}")
    assets = output_root / "doc" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BADGE_PNG, assets / "dsh-badge.png")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(PROJECT_ROOT / "addon"))
    args = parser.parse_args(argv)
    return build(Path(args.output))


if __name__ == "__main__":
    raise SystemExit(main())
