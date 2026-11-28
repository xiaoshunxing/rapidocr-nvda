#!/usr/bin/env python3
"""Build the public pure-service ``.nvda-addon`` package.

The public build contains the service API, model library, settings, and the
bundled test models. It does not contain a recognition UI, a test panel, a
self-test, or a service-only variant.

Usage:
    python scripts/build_addon.py
    python scripts/build_addon.py --out dist
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC = PROJECT_ROOT / "src"
DIST_DIR = PROJECT_ROOT / "dist"
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import build_readme_html  # noqa: E402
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
    "COPYING.txt",
    "NOTICE.md",
    "licenses/bundled-models.md",
    "licenses/rapidocr-LICENSE.txt",
    "licenses/rapidocr-MODEL_LICENSES.md",
    "licenses/onnxruntime-LICENSE.txt",
    "licenses/onnxruntime-ThirdPartyNotices.txt",
    "licenses/directml-LICENSE-Microsoft.txt",
    "licenses/numpy-LICENSE.txt",
    "licenses/opencv-LICENSE.txt",
    "licenses/opencv-3RD-PARTY.txt",
    "licenses/pillow-LICENSE.txt",
    "licenses/shapely-LICENSE.txt",
    "licenses/shapely-LICENSE_GEOS.txt",
    "licenses/pyclipper-LICENSE.txt",
    "licenses/python-bidi-COPYING-LGPL3.txt",
    "licenses/python-bidi-COPYING-GPL3.txt",
    "licenses/PyYAML-LICENSE.txt",
    "licenses/omegaconf-LICENSE.txt",
    "licenses/tqdm-LICENCE.txt",
    "licenses/colorlog-LICENSE.txt",
    "licenses/six-LICENSE.txt",
)
REQUIRED_MODELS = (
    "models/bundled/PP-OCRv6_det_tiny.onnx",
    "models/bundled/PP-OCRv6_rec_tiny.onnx",
    "models/bundled/ppocrv6_tiny_dict.txt",
)
FORBIDDEN_PATHS = (
    "globalPlugins/rapidOcrTestUi.py",
    "globalPlugins/rapidOcr/testui",
    "globalPlugins/rapidOcrUi.py",
    "testdata",
)
SKIP_SUFFIXES = (".pyc", ".pyo")
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
BUILD_PREFIX = "rapidOcr"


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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_models(staging: Path) -> list[str]:
    errors: list[str] = []
    catalog = json.loads(
        (staging / "globalPlugins" / "rapidOcr" / "catalog.json").read_text(encoding="utf-8")
    )
    hashes = {item["fileName"]: item["sha256"] for item in catalog["models"] if item.get("bundled")}
    for relative in REQUIRED_MODELS:
        path = staging / relative
        if not path.is_file():
            errors.append(f"missing bundled test model: {relative}")
            continue
        name = path.name
        expected = hashes.get(name)
        if expected and _sha256(path) != expected:
            errors.append(f"bundled test model hash mismatch: {relative}")
    return errors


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
    if "Powered by dsh" not in manifest.get("description", ""):
        errors.append("manifest description is missing the dsh attribution line")

    for language in ("en", "zh_CN"):
        doc = staging / "doc" / language / "readme.html"
        if not doc.is_file():
            errors.append(f"missing generated documentation: {doc.relative_to(staging)}")
    if not (staging / "doc" / "dsh-badge.png").is_file():
        errors.append("missing dsh badge asset")
    if not (staging / "locale" / "zh_CN" / "LC_MESSAGES" / "nvda.mo").is_file():
        errors.append("missing compiled zh_CN catalog")
    for relative in REQUIRED_LICENSES:
        if not (staging / relative).is_file():
            errors.append(f"missing license file: {relative}")
    errors.extend(validate_models(staging))

    for relative in FORBIDDEN_PATHS:
        if (staging / relative).exists():
            errors.append(f"forbidden test artifact in package: {relative}")
    for path in staging.rglob("*"):
        relative = path.relative_to(staging)
        if "__pycache__" in relative.parts:
            continue
        if str(relative).replace("\\", "/").startswith("globalPlugins/rapidOcr/lib/"):
            continue
        if path.is_file() and path.suffix.lower() in {".pyc", ".pyo"}:
            errors.append(f"bytecode in package: {relative}")
    return errors


def build(out_dir: Path) -> int:
    if not SRC.is_dir():
        print(f"missing source directory: {SRC}", file=sys.stderr)
        return 2
    lib = SRC / "globalPlugins" / "rapidOcr" / "lib"
    if not lib.is_dir():
        print(f"missing vendored lib: {lib}\nrun scripts/fetch_libs.ps1 first", file=sys.stderr)
        return 2

    manifest = read_manifest(SRC / "manifest.ini")
    missing = [field for field in REQUIRED_MANIFEST_FIELDS if not manifest.get(field)]
    if missing:
        print(f"manifest.ini missing required fields: {', '.join(missing)}", file=sys.stderr)
        return 2
    version = manifest["version"]

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{BUILD_PREFIX}-{version}.nvda-addon"
    if target.exists():
        target.unlink()

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "addon"
        shutil.copytree(SRC, staging)
        shutil.copy2(PROJECT_ROOT / "COPYING.txt", staging / "COPYING.txt")
        shutil.copy2(PROJECT_ROOT / "NOTICE.md", staging / "NOTICE.md")

        i18n.compile_catalogs(staging)
        build_readme_html.build(staging)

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
            if any(part in SKIP_DIRS for part in relative.parts):
                continue
            if relative.suffix in SKIP_SUFFIXES:
                continue
            files.append((path, relative))
        with zipfile.ZipFile(
            target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            for path, relative in files:
                archive.write(path, arcname=relative.as_posix())

    size = target.stat().st_size
    total = sum(path.stat().st_size for path in SRC.rglob("*") if path.is_file())
    print(f"built {target}")
    print(
        f"  files: {len(files)}  compressed: {size / (1024**2):.1f} MiB  "
        f"source: {total / (1024**2):.1f} MiB"
    )
    if size > 85 * 1024 * 1024:
        print("error: package exceeds the 85 MiB budget", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DIST_DIR))
    args = parser.parse_args(argv)
    return build(Path(args.out))


if __name__ == "__main__":
    raise SystemExit(main())
