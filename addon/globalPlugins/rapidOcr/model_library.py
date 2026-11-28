"""Local model library: scanning, importing, optional verification.

Everything here is strictly local: no network access, no automatic download.
The library root defaults to ``%configPath%/rapidOcr/models`` and can be
overridden in the add-on settings.  A read-only *bundled* directory ships the
minimal example models (PP-OCRv6 tiny det + tiny rec) so the add-on works out
of the box.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from . import bootstrap
from .catalog import Catalog, CatalogModel

TASKS = ("det", "rec", "cls")
TASK_LABELS = {"det": "Detection", "rec": "Recognition", "cls": "Classification"}
SOURCE_BUNDLED = "bundled"
SOURCE_LIBRARY = "library"

_INDEX_VERSION = 1
PROBLEM_HASH_MISMATCH = "HASH_MISMATCH"
PROBLEM_EMPTY_FILE = "EMPTY_FILE"
PROBLEM_UNREADABLE = "UNREADABLE"
PROBLEM_MISSING_DICT = "MISSING_DICT"
PROBLEM_MISSING_MODEL = "MISSING_MODEL"
_HARD_PROBLEM_CODES = {
    PROBLEM_HASH_MISMATCH,
    PROBLEM_EMPTY_FILE,
    PROBLEM_UNREADABLE,
    PROBLEM_MISSING_DICT,
    PROBLEM_MISSING_MODEL,
}


@dataclass
class ModelEntry:
    id: str
    task: str
    source: str
    path: Path
    rel_path: str
    size_bytes: int
    mtime: float = 0.0
    sha256: str | None = None
    verified: bool | None = None
    key: str | None = None
    ocr_version: str | None = None
    lang: str | None = None
    model_type: str | None = None
    dict_path: Path | None = None
    problems: list[str] = field(default_factory=list)
    problem_codes: list[str] = field(default_factory=list)
    usable: bool = False

    @property
    def display_name(self) -> str:
        if self.key and self.ocr_version:
            model = self._catalog_model
            if model is not None:
                return model.display_name
        return f"{TASK_LABELS.get(self.task, self.task)}: {self.path.name}"

    @property
    def _catalog_model(self) -> CatalogModel | None:
        return _CATALOG_REF[0].by_key(self.key) if self.key and _CATALOG_REF[0] else None

    def to_index(self) -> dict:
        return {
            "id": self.id,
            "task": self.task,
            "source": self.source,
            "rel_path": self.rel_path,
            "size_bytes": self.size_bytes,
            "mtime": self.mtime,
            "sha256": self.sha256,
            "verified": self.verified,
            "key": self.key,
            "problems": list(self.problems),
            "problem_codes": list(self.problem_codes),
        }

    def reload_from_path(self) -> None:
        stat = self.path.stat()
        self.size_bytes = stat.st_size
        self.mtime = stat.st_mtime


#: Set while a ModelLibrary is alive; used by ModelEntry.display_name without
#: threading a catalog reference through every entry.
_CATALOG_REF: list[Catalog | None] = [None]


@dataclass
class ImportReport:
    imported: list[ModelEntry] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    error_codes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        parts = [f"Imported {len(self.imported)} model(s)"]
        if self.skipped:
            parts.append(f"skipped {len(self.skipped)}")
        if self.errors:
            parts.append(f"failed {len(self.errors)}")
        return ", ".join(parts)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize_rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace("\\", "/")
    except ValueError:
        return path.name


class ModelLibrary:
    def __init__(
        self,
        root: Path | str | None = None,
        *,
        catalog: Catalog | None = None,
        bundled_dir: Path | str | None = None,
        index_path: Path | str | None = None,
        verify: bool = True,
        require_verified: bool = True,
        allow_bundled_fallback: bool = True,
    ):
        self.catalog = catalog or Catalog()
        _CATALOG_REF[0] = self.catalog
        self._root = Path(root) if root else None
        self.bundled_dir = Path(bundled_dir) if bundled_dir else bootstrap.bundled_models_dir()
        self.index_path = Path(index_path) if index_path else bootstrap.data_dir() / "library.json"
        self.verify = verify
        self.require_verified = require_verified
        self.allow_bundled_fallback = allow_bundled_fallback
        self._entries: list[ModelEntry] = []
        self._cache: dict[str, dict] = {}
        self._loaded_index = False

    # ------------------------------------------------------------------ root
    @property
    def root(self) -> Path:
        return self._root or (bootstrap.data_dir() / "models")

    def set_root(self, root: Path | str | None) -> None:
        self._root = Path(root) if root else None
        self._entries = []

    def ensure_root(self) -> Path:
        root = self.root
        root.mkdir(parents=True, exist_ok=True)
        return root

    # ----------------------------------------------------------------- index
    def _load_index(self) -> None:
        if self._loaded_index:
            return
        self._loaded_index = True
        try:
            payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if payload.get("schemaVersion") != _INDEX_VERSION:
            return
        for item in payload.get("entries", []):
            rel = item.get("rel_path")
            if rel:
                self._cache[rel] = item

    def _save_index(self) -> None:
        try:
            self.index_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schemaVersion": _INDEX_VERSION,
                "scannedAt": time.time(),
                "entries": [entry.to_index() for entry in self._entries],
            }
            tmp = self.index_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.index_path)
        except OSError:
            pass

    # ------------------------------------------------------------------ scan
    def scan(self, force_hash: bool = False) -> list[ModelEntry]:
        self._load_index()
        entries: list[ModelEntry] = []
        entries.extend(self._scan_dir(self.bundled_dir, SOURCE_BUNDLED, force_hash))
        entries.extend(self._scan_dir(self.root, SOURCE_LIBRARY, force_hash))
        self._entries = entries
        # Refresh the in-memory cache so a subsequent scan in the same process
        # can reuse hashes/verification results without recomputing them.
        self._cache = {f"{entry.source}:{entry.rel_path}": entry.to_index() for entry in entries}
        self._save_index()
        return list(self._entries)

    def _scan_dir(self, directory: Path, source: str, force_hash: bool) -> list[ModelEntry]:
        if not directory or not directory.is_dir():
            return []
        # Avoid scanning the import staging area itself.
        result = []
        for path in sorted(directory.rglob("*.onnx")):
            if ".importing" in path.parts:
                continue
            rel = _normalize_rel(path, directory)
            entry = self._make_entry(path, rel, source, force_hash)
            if entry is not None:
                result.append(entry)
        return result

    def _make_entry(self, path: Path, rel: str, source: str, force_hash: bool) -> ModelEntry | None:
        entry_id = f"{source}:{rel}"
        try:
            stat = path.stat()
        except OSError as exc:
            return ModelEntry(
                id=entry_id,
                task="unknown",
                source=source,
                path=path,
                rel_path=rel,
                size_bytes=0,
                problems=[f"Unable to read: {exc}"],
                problem_codes=[PROBLEM_UNREADABLE],
            )
        entry = ModelEntry(
            id=entry_id,
            task="unknown",
            source=source,
            path=path,
            rel_path=rel,
            size_bytes=stat.st_size,
            mtime=stat.st_mtime,
        )
        catalog_model = self.catalog.by_file_name(path.name)
        cached = self._cache.get(f"{source}:{rel}", {})
        cache_valid = (
            cached.get("size_bytes") == stat.st_size
            and abs(float(cached.get("mtime", 0)) - stat.st_mtime) < 1e-6
        )

        if catalog_model is not None:
            entry.key = catalog_model.key
            entry.task = catalog_model.task
            entry.ocr_version = catalog_model.ocr_version
            entry.lang = catalog_model.lang
            entry.model_type = catalog_model.model_type
        elif cache_valid and cached.get("key"):
            entry.key = cached["key"]
            entry.task = cached.get("task", "unknown")

        if entry.task == "unknown":
            entry.task = self._guess_task(path)

        if stat.st_size <= 0:
            entry.problems.append("Model file is empty.")
            entry.problem_codes.append(PROBLEM_EMPTY_FILE)
            return entry

        digest: str | None = None
        if cache_valid and cached.get("sha256") and not force_hash:
            digest = cached["sha256"]
        elif self.verify or force_hash or source == SOURCE_BUNDLED:
            digest = sha256_of(path)
        entry.sha256 = digest

        entry.verified, entry.problems, entry.problem_codes = self._verify(
            entry, digest, catalog_model, cached, cache_valid
        )
        entry.dict_path = self._resolve_dict(entry)
        if entry.task == "rec" and entry.dict_path is None:
            entry.problems.append(
                "Recognition model is missing its dictionary (.txt in the same directory)."
            )
            entry.problem_codes.append(PROBLEM_MISSING_DICT)

        blocking = [code for code in entry.problem_codes if code in _HARD_PROBLEM_CODES]
        entry.usable = (
            entry.task in TASKS
            and not blocking
            and (entry.verified is True or not self.require_verified)
        )
        return entry

    def _verify(
        self,
        entry: ModelEntry,
        digest: str | None,
        catalog_model: CatalogModel | None,
        cached: dict,
        cache_valid: bool,
    ) -> tuple[bool | None, list[str], list[str]]:
        problems: list[str] = []
        codes: list[str] = []
        if not self.verify and not cache_valid:
            return (cached.get("verified") if cache_valid else None), problems, codes
        if catalog_model is not None:
            if digest is None:
                return None, problems, codes
            if digest == catalog_model.sha256:
                return True, problems, codes
            return (
                False,
                [f"Hash mismatch (expected {catalog_model.sha256[:12]}…, got {digest[:12]}…)"],
                [PROBLEM_HASH_MISMATCH],
            )
        # custom model: optional sidecar hash file
        expected = self._read_sidecar_hash(entry.path)
        if expected:
            if digest is None:
                digest = sha256_of(entry.path)
            entry.sha256 = digest
            if digest.lower() == expected.lower():
                return True, problems, codes
            return (
                False,
                [f"Hash mismatch (sidecar expected {expected[:12]}…)"],
                [PROBLEM_HASH_MISMATCH],
            )
        if cache_valid and cached.get("verified") is True and cached.get("sha256") == digest:
            return True, problems, codes
        return None, problems, codes

    @staticmethod
    def _read_sidecar_hash(path: Path) -> str | None:
        for candidate in (path.with_suffix(path.suffix + ".sha256"), path.with_suffix(".sha256")):
            try:
                text = candidate.read_text(encoding="utf-8", errors="ignore").strip()
            except OSError:
                continue
            token = text.split()[0] if text else ""
            if len(token) >= 32 and all(ch in "0123456789abcdefABCDEF" for ch in token):
                return token
        return None

    @staticmethod
    def _guess_task(path: Path) -> str:
        lowered = f"{path.parent.name}/{path.stem}".lower()
        for task in TASKS:
            if task in lowered.split("/") or f"_{task}" in lowered or lowered.startswith(task):
                return task
        return "unknown"

    def _resolve_dict(self, entry: ModelEntry) -> Path | None:
        if entry.task != "rec":
            return None
        directory = entry.path.parent
        preferred: list[Path] = []
        catalog_model = self.catalog.by_key(entry.key) if entry.key else None
        if catalog_model and catalog_model.dict_file:
            preferred.append(directory / catalog_model.dict_file)
        preferred.extend(
            [
                entry.path.with_suffix(".txt"),
                directory / "dict.txt",
                directory / "ppocr_keys_v1.txt",
            ]
        )
        for candidate in preferred:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
        texts = [p for p in directory.glob("*.txt") if p.is_file() and p.stat().st_size > 0]
        if len(texts) == 1:
            return texts[0]
        return None

    # --------------------------------------------------------------- queries
    def entries(self) -> list[ModelEntry]:
        return list(self._entries)

    def by_id(self, entry_id: str) -> ModelEntry | None:
        for entry in self._entries:
            if entry.id == entry_id:
                return entry
        return None

    def usable_models(self, task: str | None = None) -> list[ModelEntry]:
        models = [entry for entry in self._entries if entry.usable]
        if task:
            models = [entry for entry in models if entry.task == task]
        return models

    def resolve_selection(self, det_model: str = "", rec_model: str = "", cls_model: str = "off"):
        """Return ``(det_entry, rec_entry, cls_entry_or_None)`` for the engine.

        Empty selection falls back to the bundled example models (if enabled),
        then to the first usable local model.
        """
        det = self._resolve_one("det", det_model)
        rec = self._resolve_one("rec", rec_model)
        cls = None
        if cls_model and cls_model not in ("off", ""):
            cls = self._resolve_one("cls", cls_model)
        if cls is None and cls_model == "auto":
            cls = next(iter(self.usable_models("cls")), None)
        return det, rec, cls

    def _resolve_one(self, task: str, wanted: str):
        if wanted:
            entry = self.by_id(wanted) or self._match_key(wanted)
            if entry and entry.usable:
                return entry
        if self.allow_bundled_fallback:
            for entry in self._entries:
                if entry.task == task and entry.source == SOURCE_BUNDLED and entry.usable:
                    return entry
        return next(iter(self.usable_models(task)), None)

    def _match_key(self, key: str):
        for entry in self._entries:
            if entry.key == key and entry.usable:
                return entry
        return None

    # --------------------------------------------------------------- imports
    def import_files(
        self,
        paths: list[Path | str],
        *,
        task: str | None = None,
        lang: str | None = None,
        verify: bool | None = None,
    ) -> ImportReport:
        report = ImportReport()
        verify = self.verify if verify is None else verify
        files = [Path(p) for p in paths if Path(p).is_file()]
        onnx_files = [p for p in files if p.suffix.lower() == ".onnx"]
        dict_files = [p for p in files if p.suffix.lower() == ".txt"]
        if not onnx_files:
            report.errors.append("No .onnx model file selected.")
            report.error_codes.append("NO_ONNX")
            return report

        root = self.ensure_root()
        staging = root / ".importing" / uuid.uuid4().hex
        staging.mkdir(parents=True, exist_ok=True)
        try:
            for onnx_path in onnx_files:
                try:
                    entry = self._import_one(
                        onnx_path, task, lang, verify, dict_files, staging, root
                    )
                    if entry is None:
                        report.skipped.append(str(onnx_path))
                    else:
                        report.imported.append(entry)
                except Exception as exc:  # noqa: BLE001 - report to caller
                    report.errors.append(f"{onnx_path.name}: {exc}")
                    report.error_codes.append("IMPORT_FAILED")
        finally:
            shutil.rmtree(staging, ignore_errors=True)
            try:
                (root / ".importing").rmdir()
            except OSError:
                pass
        self.scan()
        return report

    def _import_one(
        self,
        onnx_path: Path,
        task: str | None,
        lang: str | None,
        verify: bool,
        dict_files: list[Path],
        staging: Path,
        root: Path,
    ):
        catalog_model = self.catalog.by_file_name(onnx_path.name)
        inferred_task = (
            catalog_model.task if catalog_model else (task or self._guess_task(onnx_path))
        )
        if inferred_task not in TASKS:
            raise ValueError(
                "Cannot determine the model type; pass det, rec, or cls when importing."
            )

        digest = sha256_of(onnx_path)
        catalog_by_sha = self.catalog.by_sha256(digest)
        if catalog_model is None and catalog_by_sha is not None:
            catalog_model = catalog_by_sha
        if verify and catalog_model is not None and digest != catalog_model.sha256:
            raise ValueError("Hash mismatch: the file does not match the official model.")

        # de-duplicate: same content already in the library
        for existing in self._entries:
            if (
                existing.task == inferred_task
                and existing.sha256 == digest
                and existing.source == SOURCE_LIBRARY
            ):
                return None

        destination_dir = root / inferred_task
        destination_dir.mkdir(parents=True, exist_ok=True)
        target = destination_dir / onnx_path.name
        if target.exists():
            stem, suffix = target.stem, target.suffix
            counter = 2
            while target.exists():
                target = destination_dir / f"{stem} ({counter}){suffix}"
                counter += 1

        staged_model = staging / target.name
        shutil.copy2(onnx_path, staged_model)
        if sha256_of(staged_model) != digest:
            raise ValueError("Hash mismatch after copy (disk error).")

        dict_path: Path | None = None
        if inferred_task == "rec":
            dict_source = self._pick_dict_for(onnx_path, dict_files)
            if dict_source is None:
                expected = catalog_model.dict_file if catalog_model else "*.txt"
                raise ValueError(
                    f"Recognition model requires a dictionary file ({expected}); "
                    "select it together with the model."
                )
            dict_path = destination_dir / (target.stem + ".txt")
            shutil.copy2(dict_source, staging / dict_path.name)

        # atomic-ish commit: staging -> destination
        for staged in staging.iterdir():
            final = destination_dir / staged.name
            if final.exists():
                raise ValueError(f"Target file already exists: {final.name}")
            os.replace(staged, final)

        return ModelEntry(
            id=f"{SOURCE_LIBRARY}:{_normalize_rel(target, root)}",
            task=inferred_task,
            source=SOURCE_LIBRARY,
            path=target,
            rel_path=_normalize_rel(target, root),
            size_bytes=target.stat().st_size,
            mtime=target.stat().st_mtime,
            sha256=digest,
            verified=(digest == catalog_model.sha256) if catalog_model else None,
            key=catalog_model.key if catalog_model else None,
            ocr_version=catalog_model.ocr_version if catalog_model else None,
            lang=lang or (catalog_model.lang if catalog_model else None),
            model_type=catalog_model.model_type if catalog_model else None,
            dict_path=dict_path,
            problems=[],
            usable=True,
        )

    @staticmethod
    def _pick_dict_for(onnx_path: Path, dict_files: list[Path]) -> Path | None:
        if not dict_files:
            return None
        for candidate in dict_files:
            if candidate.stem == onnx_path.stem:
                return candidate
        if len(dict_files) == 1:
            return dict_files[0]
        return dict_files[0]

    # ----------------------------------------------------------------- delete
    def remove(self, entry: ModelEntry) -> None:
        if entry.source == SOURCE_BUNDLED:
            raise ValueError("The sample models built into the plugin cannot be deleted.")
        try:
            entry.path.unlink()
        except OSError as exc:
            raise OSError(f"Unable to delete the model file:{exc}") from exc
        if entry.dict_path and entry.dict_path.exists():
            try:
                entry.dict_path.unlink()
            except OSError:
                pass
        self._entries = [item for item in self._entries if item.id != entry.id]
        self._save_index()

    def disk_usage(self) -> int:
        return sum(entry.size_bytes for entry in self._entries)

    def verify_entry(self, entry: ModelEntry) -> ModelEntry:
        if entry.source == SOURCE_LIBRARY:
            self.scan(force_hash=True)
        else:
            self.scan(force_hash=True)
        refreshed = self.by_id(entry.id) or entry
        return refreshed

    def broken_entries(self) -> list[ModelEntry]:
        return [entry for entry in self._entries if not entry.usable]
