"""Package-level tests: build the .nvda-addon zip and inspect its contents."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ADDON = PROJECT_ROOT / "addon"
LIB = ADDON / "globalPlugins" / "rapidOcr" / "lib"
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

import build_addon  # noqa: E402

pytestmark = pytest.mark.skipif(
    not LIB.is_dir(), reason="vendored runtime missing (run tools/fetch_libs.ps1)"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(profile: str, tmp_path: Path) -> Path:
    assert build_addon.build(profile, tmp_path) == 0
    packages = sorted(tmp_path.glob("*.nvda-addon"))
    assert len(packages) == 1
    return packages[0]


def names(package: Path) -> list[str]:
    with zipfile.ZipFile(package) as archive:
        return archive.namelist()


def test_standard_package(tmp_path):
    package = build("standard", tmp_path)
    manifest = build_addon.read_manifest(ADDON / "manifest.ini")
    assert package.name == f"{manifest['name']}-{manifest['version']}.nvda-addon"
    assert package.stat().st_size < 85 * 1024 * 1024

    entries = names(package)
    assert "manifest.ini" in entries
    assert "doc/en/readme.html" in entries
    assert "doc/zh_CN/readme.html" in entries
    assert "doc/assets/dsh-badge.png" in entries
    assert "locale/zh_CN/LC_MESSAGES/nvda.mo" in entries
    assert "globalPlugins/rapidOcrTestUi.py" in entries
    assert any(name.startswith("globalPlugins/rapidOcr/testui/") for name in entries)
    assert "models/bundled/PP-OCRv6_det_tiny.onnx" in entries
    assert not any(name.startswith(("dev/", "dist/")) for name in entries)
    assert not any(name.endswith((".pyc", ".pyo")) for name in entries)
    assert not any("__pycache__" in name for name in entries)


def test_service_package_excludes_test_ui(tmp_path):
    package = build("service", tmp_path)
    entries = names(package)
    assert not any("testui" in name or "rapidOcrTestUi" in name for name in entries)
    assert "globalPlugins/rapidOcrTestUi.py" not in entries


def test_manifest_fields():
    manifest = build_addon.read_manifest(ADDON / "manifest.ini")
    for field in build_addon.REQUIRED_MANIFEST_FIELDS:
        assert manifest.get(field), f"missing manifest field: {field}"
    assert manifest["url"].startswith("https://")
    assert "example" + ".com" not in manifest["url"]
    assert manifest["docFileName"] == "readme.html"


def test_bundled_model_hashes_match_catalog():
    catalog = json.loads(
        (ADDON / "globalPlugins" / "rapidOcr" / "catalog.json").read_text(encoding="utf-8")
    )
    bundled = {
        item["fileName"]: item["sha256"] for item in catalog["models"] if item.get("bundled")
    }
    assert bundled
    for name, expected in bundled.items():
        actual = sha256(ADDON / "models" / "bundled" / name)
        assert actual == expected, f"{name} hash mismatch"


def test_required_licenses_present():
    for name in build_addon.REQUIRED_LICENSES:
        assert (ADDON / "licenses" / name).is_file(), f"missing license: {name}"
