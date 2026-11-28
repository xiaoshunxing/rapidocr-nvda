from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from globalPlugins.rapidOcr.catalog import Catalog
from globalPlugins.rapidOcr.model_library import (
    SOURCE_BUNDLED,
    SOURCE_LIBRARY,
    ModelLibrary,
)

DET_TINY = "PP-OCRv6_det_tiny.onnx"
REC_TINY = "PP-OCRv6_rec_tiny.onnx"
REC_DICT = "ppocrv6_tiny_dict.txt"


def make_library(tmp_path: Path, bundled_dir: Path, **kwargs) -> ModelLibrary:
    root = tmp_path / "models"
    root.mkdir(exist_ok=True)
    return ModelLibrary(
        root=root,
        catalog=Catalog(),
        bundled_dir=bundled_dir,
        index_path=tmp_path / "library.json",
        **kwargs,
    )


def copy_bundled(bundled_dir: Path, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bundled_dir / DET_TINY, target)
    return target


def test_scan_finds_verified_bundled_models(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    entries = library.scan()
    by_name = {entry.path.name: entry for entry in entries}
    assert set(by_name) >= {DET_TINY, REC_TINY}

    det = by_name[DET_TINY]
    assert det.task == "det"
    assert det.source == SOURCE_BUNDLED
    assert det.verified is True
    assert det.usable is True
    assert det.key == "multi_PP-OCRv6_det_tiny"

    rec = by_name[REC_TINY]
    assert rec.task == "rec"
    assert rec.verified is True
    assert rec.dict_path is not None and rec.dict_path.name == REC_DICT
    assert rec.usable is True


def test_hash_mismatch_blocks_model(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    library.ensure_root()
    bad = library.root / "det" / DET_TINY
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"not an onnx file")
    entries = library.scan()
    entry = next(item for item in entries if item.source == SOURCE_LIBRARY and item.path == bad)
    assert entry.verified is False
    assert "HASH_MISMATCH" in entry.problem_codes
    assert entry.usable is False


def test_verify_disabled_accepts_unverified_model(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir, verify=False, require_verified=False)
    library.ensure_root()
    bad = library.root / "det" / DET_TINY
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"not an onnx file")
    entries = library.scan()
    entry = next(item for item in entries if item.source == SOURCE_LIBRARY and item.path == bad)
    assert entry.verified is None
    assert entry.usable is True


def test_custom_model_with_sidecar_hash(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    root = library.ensure_root()
    model = root / "rec" / "my-rec.onnx"
    model.parent.mkdir(parents=True, exist_ok=True)
    model.write_bytes(b"custom model bytes")
    (root / "rec" / "my-rec.txt").write_text("一\n二\n三\n", encoding="utf-8")
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    model.with_suffix(".onnx.sha256").write_text(digest + "\n", encoding="utf-8")

    entries = library.scan()
    entry = next(item for item in entries if item.path == model)
    assert entry.task == "rec"
    assert entry.verified is True
    assert entry.usable is True
    assert entry.dict_path is not None


def test_rec_model_without_dict_is_unusable(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    root = library.ensure_root()
    model = root / "rec" / "no-dict.onnx"
    model.parent.mkdir(parents=True, exist_ok=True)
    model.write_bytes(b"bytes")
    entries = library.scan()
    entry = next(item for item in entries if item.path == model)
    assert "MISSING_DICT" in entry.problem_codes
    assert entry.usable is False


def test_import_model_and_deduplicate(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    source = tmp_path / DET_TINY
    shutil.copy2(bundled_dir / DET_TINY, source)

    report = library.import_files([source], verify=True)
    assert report.ok
    assert len(report.imported) == 1
    imported = report.imported[0]
    assert imported.source == SOURCE_LIBRARY
    assert imported.verified is True
    assert imported.path.exists()

    second = library.import_files([source], verify=True)
    assert second.ok
    assert not second.imported
    assert second.skipped


def test_import_rec_requires_dict(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    source = tmp_path / REC_TINY
    shutil.copy2(bundled_dir / REC_TINY, source)
    report = library.import_files([source], verify=True)
    assert not report.ok
    assert any("dictionary" in error.lower() for error in report.errors)


def test_import_custom_model_without_verification(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir, verify=False, require_verified=False)
    source = tmp_path / "custom_det.onnx"
    source.write_bytes(b"custom detector")
    report = library.import_files([source], task="det", verify=False)
    assert report.ok
    assert report.imported[0].task == "det"
    assert report.imported[0].verified is None


def test_import_corrupted_official_model_fails(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    source = tmp_path / DET_TINY
    shutil.copy2(bundled_dir / DET_TINY, source)
    with source.open("ab") as handle:
        handle.write(b"corruption")
    report = library.import_files([source], verify=True)
    assert not report.ok
    assert any("hash mismatch" in error.lower() for error in report.errors)


def test_bundled_model_cannot_be_removed(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    library.scan()
    bundled = next(entry for entry in library.entries() if entry.source == SOURCE_BUNDLED)
    with pytest.raises(ValueError):
        library.remove(bundled)


def test_imported_model_can_be_removed(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    source = tmp_path / DET_TINY
    shutil.copy2(bundled_dir / DET_TINY, source)
    report = library.import_files([source], verify=True)
    entry = report.imported[0]
    library.remove(entry)
    assert not entry.path.exists()
    assert library.by_id(entry.id) is None


def test_resolve_selection_falls_back_to_bundled(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    library.scan()
    det, rec, cls = library.resolve_selection()
    assert det is not None and det.source == SOURCE_BUNDLED
    assert rec is not None and rec.source == SOURCE_BUNDLED
    assert cls is None


def test_scan_cache_reuses_hash(tmp_path, bundled_dir):
    library = make_library(tmp_path, bundled_dir)
    library.scan()
    hashes = {entry.id: entry.sha256 for entry in library.entries()}
    # second scan with verification off must reuse the cached hash and state
    library.verify = False
    library.scan()
    assert {entry.id: entry.sha256 for entry in library.entries()} == hashes
    assert all(
        entry.verified is True for entry in library.entries() if entry.source == SOURCE_BUNDLED
    )
