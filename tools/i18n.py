#!/usr/bin/env python3
"""Gettext catalog helpers for the add-on.

Commands:
    python tools/i18n.py extract   # write addon/locale/rapidOcr.pot
    python tools/i18n.py compile   # compile all addon/locale/**/nvda.po
    python tools/i18n.py check     # verify catalogs and source translation setup

The build script calls ``compile`` into a staging directory so the source tree
never contains generated ``.mo`` files.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

import polib

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ADDON = PROJECT_ROOT / "addon"
PACKAGE = ADDON / "globalPlugins" / "rapidOcr"
LOCALE = ADDON / "locale"
POT = LOCALE / "rapidOcr.pot"
CJK = re.compile(r"[\u4e00-\u9fff]")

SOURCE_FILES = sorted(PACKAGE.rglob("*.py")) + [ADDON / "globalPlugins" / "rapidOcrTestUi.py"]


def _source_files() -> list[Path]:
    return [path for path in SOURCE_FILES if "lib" not in path.parts and path.is_file()]


def extract_msgids(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Name) or node.func.id != "_":
            continue
        if not node.args:
            continue
        arg = node.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            found.append((node.lineno, node.col_offset, arg.value))
    found.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in found]


def uses_gettext(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
        for node in ast.walk(tree)
    )


def all_msgids() -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for path in _source_files():
        result[str(path.relative_to(PROJECT_ROOT))] = set(extract_msgids(path))
    return result


def extract() -> int:
    POT.parent.mkdir(parents=True, exist_ok=True)
    po = polib.POFile()
    po.metadata = {
        "Project-Id-Version": "rapidOcr 1.0.0",
        "Report-Msgid-Bugs-To": "https://github.com/xiaoshunxing/rapidocr-nvda/issues",
        "POT-Creation-Date": "2026-11-28 00:00+0800",
        "MIME-Version": "1.0",
        "Content-Type": "text/plain; charset=UTF-8",
        "Content-Transfer-Encoding": "8bit",
    }
    for msgid in sorted({item for values in all_msgids().values() for item in values}):
        po.append(polib.POEntry(msgid=msgid, msgstr=""))
    po.save(str(POT))
    print(f"wrote {POT} with {len(po)} entries")
    return 0


def _po_files() -> list[Path]:
    return sorted(LOCALE.glob("*/LC_MESSAGES/nvda.po"))


def compile_catalogs(output_root: Path | None = None) -> int:
    output_root = output_root or ADDON
    count = 0
    for po_path in _po_files():
        language = po_path.parent.parent.name
        target = Path(output_root) / "locale" / language / "LC_MESSAGES" / "nvda.mo"
        target.parent.mkdir(parents=True, exist_ok=True)
        po = polib.pofile(str(po_path))
        po.save_as_mofile(str(target))
        print(f"compiled {po_path.relative_to(PROJECT_ROOT)} -> {target}")
        count += 1
    if not count:
        print("no .po catalogs found", file=sys.stderr)
        return 1
    return 0


def check() -> int:
    errors: list[str] = []
    msgids = all_msgids()

    for path in _source_files():
        source = path.read_text(encoding="utf-8")
        rel = path.relative_to(PROJECT_ROOT)
        if CJK.search(source):
            errors.append(f"{rel}: contains CJK characters (translate to English)")
        if uses_gettext(path) and "initTranslation()" not in source:
            errors.append(f"{rel}: uses _() but does not call addonHandler.initTranslation()")

    catalogs = _po_files()
    if not catalogs:
        errors.append("no gettext catalogs under addon/locale/")
    for po_path in catalogs:
        po = polib.pofile(str(po_path))
        source_ids = set().union(*msgids.values()) if msgids else set()
        catalog_ids = {entry.msgid for entry in po if not entry.obsolete}
        missing = source_ids - catalog_ids
        if missing:
            for item in sorted(missing)[:10]:
                errors.append(f"{po_path.relative_to(PROJECT_ROOT)}: missing msgid {item[:80]!r}")
        empty = [entry.msgid for entry in po if not entry.obsolete and not entry.msgstr.strip()]
        if empty:
            for item in empty[:10]:
                errors.append(
                    f"{po_path.relative_to(PROJECT_ROOT)}: empty msgstr for {item[:80]!r}"
                )

    manifest = LOCALE / "zh_CN" / "manifest.ini"
    if not manifest.is_file():
        errors.append("addon/locale/zh_CN/manifest.ini is missing")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        f"i18n check passed: {len(catalogs)} catalog(s), {len(set().union(*msgids.values()))} msgids"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("extract", "compile", "check"))
    parser.add_argument("--output-root", default="")
    args = parser.parse_args(argv)
    if args.command == "extract":
        return extract()
    if args.command == "compile":
        return compile_catalogs(Path(args.output_root) if args.output_root else None)
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
