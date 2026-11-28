#!/usr/bin/env python3
"""Build a ``.nvda-addon`` package.

Profiles
--------
* ``standard`` (default) - core + recognition UI + service API.
* ``service`` - core only; for integrators. Not published.
* ``test`` - deprecated alias for ``standard``.

Usage:
    python tools/build_addon.py
    python tools/build_addon.py --profile service --out dist
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ADDON_DIR = PROJECT_ROOT / "addon"
DIST_DIR = PROJECT_ROOT / "dist"
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

import build_docs  # noqa: E402
import i18n  # noqa: E402

REQUIRED_MANIFEST_FIELDS = (
    "name",
    "summary",
    "version",
    "author",
    "description",
    "minimumNVDAVersion",
    "lastTestedNVDAVersion",
    "docFileName",
    "url",
)
REQUIRED_LICENSES = (
    "LICENSE.txt",
    "NOTICE.md",
    "bundled-models.md",
    "rapidocr-LICENSE.txt",
    "rapidocr-MODEL_LICENSES.md",
    "onnxruntime-LICENSE.txt",
    "onnxruntime-ThirdPartyNotices.txt",
    "directml-LICENSE-Microsoft.txt",
    "numpy-LICENSE.txt",
    "opencv-LICENSE.txt",
    "opencv-3RD-PARTY.txt",
    "pillow-LICENSE.txt",
    "shapely-LICENSE.txt",
    "shapely-LICENSE_GEOS.txt",
    "pyclipper-LICENSE.txt",
    "python-bidi-COPYING-LGPL3.txt",
    "python-bidi-COPYING-GPL3.txt",
    "PyYAML-LICENSE.txt",
    "omegaconf-LICENSE.txt",
    "tqdm-LICENCE.txt",
    "colorlog-LICENSE.txt",
    "six-LICENSE.txt",
)
TEST_UI_PATHS = (
    "globalPlugins/rapidOcrTestUi.py",
    "globalPlugins/rapidOcr/testui",
)
SKIP_SUFFIXES = (".pyc", ".pyo")
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
PROFILE_ALIASES = {"test": "standard"}


def read_manifest(path: Path) -> dict:
    """Parse NVDA's manifest.ini (supports triple-quoted multi-line values)."""
    text = path.read_text(encoding="utf-8")
    fields: dict[str, str] = {}
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if value.startswith('"""'):
            rest = value[3:]
            if rest.endswith('"""') and len(rest) >= 3:
                value = rest[:-3]
            else:
                chunks = [rest]
                while index < len(lines):
                    part = lines[index]
                    index += 1
                    if part.rstrip().endswith('"""'):
                        chunks.append(part.rstrip()[:-3])
                        break
                    chunks.append(part)
                value = "\n".join(chunks)
        fields[key] = value
    return fields


def should_skip(relative: Path, profile: str) -> bool:
    parts = relative.parts
    if any(part in SKIP_DIRS for part in parts):
        return True
    if relative.suffix in SKIP_SUFFIXES:
        return True
    if profile == "service":
        posix = relative.as_posix()
        for prefix in TEST_UI_PATHS:
            if posix == prefix or posix.startswith(prefix + "/"):
                return True
    return False


def validate_staging(staging: Path, manifest: dict) -> list[str]:
    errors: list[str] = []
    missing = [field for field in REQUIRED_MANIFEST_FIELDS if not manifest.get(field)]
    if missing:
        errors.append(f"manifest.ini missing required fields: {', '.join(missing)}")
    if not re.fullmatch(r"\d+\.\d+\.\d+", manifest.get("version", "")):
        errors.append("manifest version must be major.minor.patch")
    if not manifest.get("url", "").startswith("https://"):
        errors.append("manifest url must start with https://")
    if "example" + ".com" in manifest.get("url", ""):
        errors.append("manifest url still contains the placeholder host")

    for language in ("en", "zh_CN"):
        doc = staging / "doc" / language / "readme.html"
        if not doc.is_file():
            errors.append(f"missing generated documentation: {doc.relative_to(staging)}")
    if not (staging / "doc" / "assets" / "dsh-badge.png").is_file():
        errors.append("missing dsh badge asset")
    if not (staging / "locale" / "zh_CN" / "LC_MESSAGES" / "nvda.mo").is_file():
        errors.append("missing compiled zh_CN catalog")
    for name in REQUIRED_LICENSES:
        if not (staging / "licenses" / name).is_file():
            errors.append(f"missing license file: licenses/{name}")
    return errors


def build(profile: str, out_dir: Path) -> int:
    profile = PROFILE_ALIASES.get(profile, profile)
    if profile not in ("standard", "service"):
        print(f"unknown profile: {profile}", file=sys.stderr)
        return 2
    if not ADDON_DIR.is_dir():
        print(f"missing addon directory: {ADDON_DIR}", file=sys.stderr)
        return 2
    lib = ADDON_DIR / "globalPlugins" / "rapidOcr" / "lib"
    if not lib.is_dir():
        print(f"missing vendored lib: {lib}\nrun tools/fetch_libs.ps1 first", file=sys.stderr)
        return 2

    manifest = read_manifest(ADDON_DIR / "manifest.ini")
    missing = [field for field in REQUIRED_MANIFEST_FIELDS if not manifest.get(field)]
    if missing:
        print(f"manifest.ini missing required fields: {', '.join(missing)}", file=sys.stderr)
        return 2
    version = manifest["version"]
    name = manifest["name"]

    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if profile == "standard" else f"-{profile}"
    target = out_dir / f"{name}-{version}{suffix}.nvda-addon"
    if target.exists():
        target.unlink()

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "addon"
        shutil.copytree(ADDON_DIR, staging)
        i18n.compile_catalogs(staging)
        build_docs.build(staging)

        errors = validate_staging(staging, manifest)
        if errors:
            for error in errors:
                print(f"error: {error}", file=sys.stderr)
            return 1

        files = []
        for path in sorted(staging.rglob("*")):
            if path.is_dir():
                continue
            relative = path.relative_to(staging)
            if should_skip(relative, profile):
                continue
            files.append((path, relative))
        with zipfile.ZipFile(
            target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            for path, relative in files:
                archive.write(path, arcname=relative.as_posix())

    size = target.stat().st_size
    total = sum(path.stat().st_size for path in ADDON_DIR.rglob("*") if path.is_file())
    print(f"built {target}")
    print(
        f"  files: {len(files)}  compressed: {size / (1024**2):.1f} MiB  source: {total / (1024**2):.1f} MiB"
    )
    print(f"  profile: {profile}  test UI included: {profile == 'standard'}")
    if size > 85 * 1024 * 1024:
        print("error: package exceeds the 85 MiB budget", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("standard", "service", "test"), default="standard")
    parser.add_argument("--out", default=str(DIST_DIR))
    args = parser.parse_args(argv)
    return build(args.profile, Path(args.out))


if __name__ == "__main__":
    raise SystemExit(main())
