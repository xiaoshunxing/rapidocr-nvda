#!/usr/bin/env python3
"""Reject local paths, internal-only documents, and test-scaffolding references."""

from __future__ import annotations

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {
    ".git",
    ".pytest_cache",
    "__pycache__",
    "dev",
    "dist",
    "build",
    "src/globalPlugins/rapidOcr/lib",
}
FORBIDDEN = {
    "E: drive path": re.compile(r"E:\\\\"),
    "D: drive path": re.compile(r"D:\\\\"),
    "user profile path": re.compile(r"C:\\\\Users", re.IGNORECASE),
    "miniconda": re.compile(r"miniconda", re.IGNORECASE),
    "placeholder URL": re.compile(r"example\.com", re.IGNORECASE),
    "internal research path": re.compile(r"research[\\/]"),
    "internal role": re.compile(r"\bLead\b|队友|你拍板"),
    "test UI": re.compile(r"testui|rapidOcrTestUi", re.IGNORECASE),
    "self-test": re.compile(r"selftest|RAPIDOCR_NVDA_SELFTEST|run_nvda_selftest", re.IGNORECASE),
    "test data": re.compile(r"testdata", re.IGNORECASE),
    "consumer test add-on": re.compile(r"consumerTest", re.IGNORECASE),
    "recognition UI": re.compile(r"NVDA\+Shift\+R", re.IGNORECASE),
    "acceptance wording": re.compile(r"验收|测试面板|service profile|test build", re.IGNORECASE),
}
FORBIDDEN_FILES = (
    "README.zh-CN.md",
    "CODE_OF_CONDUCT.md",
    "src/testdata",
    "src/globalPlugins/rapidOcr/testui",
    "src/globalPlugins/rapidOcrTestUi.py",
    "tests/consumer_addon",
)
GUARD_FILES = {
    "scripts/check_sanitize.py",
    "scripts/build_addon.py",
    "tests/test_package.py",
}


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        if any(relative == prefix or relative.startswith(prefix + "/") for prefix in EXCLUDE_DIRS):
            continue
        if relative.startswith("src/globalPlugins/rapidOcr/lib/"):
            continue
        if relative in {"COPYING.txt"}:
            continue
        if path.suffix.lower() in {
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".onnx",
            ".pyc",
            ".dll",
            ".pyd",
            ".whl",
        }:
            continue
        files.append(path)
    return files


def main() -> int:
    errors: list[str] = []
    for relative in FORBIDDEN_FILES:
        if (PROJECT_ROOT / relative).exists():
            errors.append(f"{relative}: private/test path must not be in the public tree")

    for path in iter_files():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        for line_no, line in enumerate(text.splitlines(), 1):
            for label, pattern in FORBIDDEN.items():
                if pattern.search(line):
                    if relative in GUARD_FILES:
                        continue
                    errors.append(f"{relative}:{line_no}: {label}: {line.strip()[:150]}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"sanitize check passed: {len(iter_files())} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
