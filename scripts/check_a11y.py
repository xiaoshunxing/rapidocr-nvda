#!/usr/bin/env python3
"""Static accessibility checks for the add-on's wx UI.

Uses tokenize/AST so mentions inside comments or docstrings do not trigger
false positives.

Errors (non-zero exit):
* real code use of ``wx.SpinCtrlDouble`` / ``wx.DirPickerCtrl`` — composite
  controls whose inner HWND breaks NVDA's "preceding StaticText" association;
* ``.SetName(...)`` used as a label (has no effect on screen readers);
* a ``wx.Dialog`` without ``CreateStdDialogButtonSizer`` and ``SetEscapeId``;
* a ``wx.ListCtrl`` without a ``wx.StaticText`` label within the previous
  25 code lines.

Warnings (exit 0): input controls in a file that uses none of the NVDA label
helpers and no StaticText at all; scrolled containers to re-check manually.

Usage: python scripts/check_a11y.py [--root <addon dir>]
"""

from __future__ import annotations

import argparse
import ast
import io
import re
import tokenize
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROOT = PROJECT_ROOT / "src" / "globalPlugins"

SKIP_TOKENS = {
    tokenize.COMMENT,
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENCODING,
    tokenize.ENDMARKER,
}

FORBIDDEN_NAMES = {
    "SpinCtrlDouble": "wx.SpinCtrlDouble 是复合控件，内部编辑框没有前置 StaticText 标签",
    "DirPickerCtrl": "wx.DirPickerCtrl 是复合控件；请用 guiHelper.PathSelectionHelper",
}
INPUT_NAMES = {"TextCtrl", "Choice", "SpinCtrl", "ListCtrl", "ListBox", "TreeCtrl"}
LABEL_HELPERS = {"addLabeledControl", "associateElements", "PathSelectionHelper"}
DIALOG_BUTTON_HELPER = "CreateStdDialogButtonSizer"
DIALOG_ESCAPE = "SetEscapeId"
PANEL_RE = re.compile(r"class\s+\w+\s*\(\s*SettingsPanel\s*\)")


def _token_uses(source: str):
    """Return [(line, name, previous_token_string)] for NAME tokens only."""
    uses = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError):
        return uses
    meaningful = [tok for tok in tokens if tok.type not in SKIP_TOKENS]
    for index, tok in enumerate(meaningful):
        if tok.type != tokenize.NAME:
            continue
        previous = meaningful[index - 1].string if index else ""
        uses.append((tok.start[0], tok.string, previous))
    return uses


def _dialog_classes(source: str) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    names = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for base in node.bases:
            if (
                isinstance(base, ast.Attribute)
                and base.attr == "Dialog"
                and isinstance(base.value, ast.Name)
                and base.value.id == "wx"
            ):
                names.append(node.name)
    return names


def check_file(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    source = path.read_text(encoding="utf-8")
    name = path.relative_to(PROJECT_ROOT).as_posix()
    uses = _token_uses(source)
    names = [token for _, token, _ in uses]
    lines_with_control = {
        line for line, token, prev in uses if prev == "." and token in INPUT_NAMES
    }
    static_lines = {line for line, token, prev in uses if prev == "." and token == "StaticText"}
    list_lines = {line for line, token, prev in uses if prev == "." and token == "ListCtrl"}

    for line, token, prev in uses:
        if token in FORBIDDEN_NAMES:
            errors.append(f"{name}:{line}: 禁止 {token}（{FORBIDDEN_NAMES[token]}）")
        if token == "SetName" and prev == ".":
            errors.append(f"{name}:{line}: 禁止 .SetName(...) 作为标签（读屏不会读取）")

    for class_name in _dialog_classes(source):
        if DIALOG_BUTTON_HELPER not in names:
            errors.append(f"{name}: 对话框 {class_name} 缺少 {DIALOG_BUTTON_HELPER}")
        if DIALOG_ESCAPE not in names:
            errors.append(f"{name}: 对话框 {class_name} 缺少 {DIALOG_ESCAPE}")

    if PANEL_RE.search(source) and "StaticBoxSizer" not in names:
        errors.append(
            f"{name}: 设置面板缺少 wx.StaticBoxSizer 命名分组（分组标题不能是普通 StaticText，否则读屏不播报分组名）"
        )

    for line in sorted(list_lines):
        window = [static_line for static_line in static_lines if 0 < line - static_line <= 25]
        if not window:
            errors.append(f"{name}:{line}: wx.ListCtrl 前 25 行没有 wx.StaticText 标签")

    if lines_with_control and not (set(names) & LABEL_HELPERS) and not static_lines:
        warnings.append(f"{name}: 含输入控件但未见标签辅助函数或 StaticText，请人工确认标签")
    if "ScrolledWindow" in names or "scrolledpanel" in names:
        warnings.append(f"{name}: 使用滚动容器，请人工确认 Tab 顺序与标签关联")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    args = parser.parse_args(argv)

    root = Path(args.root)
    files = [
        path for path in sorted(root.rglob("*.py")) if "lib" not in path.relative_to(root).parts
    ]
    errors: list[str] = []
    warnings: list[str] = []
    for path in files:
        file_errors, file_warnings = check_file(path)
        errors.extend(file_errors)
        warnings.extend(file_warnings)

    for warning in warnings:
        print(f"WARN  {warning}")
    for error in errors:
        print(f"ERROR {error}")
    print(f"checked {len(files)} files, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
