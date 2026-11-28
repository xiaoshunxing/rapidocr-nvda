"""Catalog loading and lookup helpers.

``catalog.json`` is generated at build time by ``tools/gen_catalog.py``.  It is
only used to *identify* local model files, to look up expected SHA256 hashes
and character dictionary names, and to display human readable metadata.  It
never triggers any download.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import bootstrap

CATALOG_FILE = bootstrap.package_dir() / "catalog.json"


@dataclass(frozen=True)
class CatalogModel:
    key: str
    task: str
    ocr_version: str
    lang: str
    model_type: str
    paddle_model: str
    file_name: str
    url: str
    size_bytes: int
    sha256: str
    dict_file: str | None
    dict_url: str | None
    engine: str
    bundled: bool

    @property
    def display_name(self) -> str:
        version = self.ocr_version.replace("PP-OCR", "")
        parts = [f"OCR{version}"]
        if self.model_type:
            parts.append(self.model_type)
        if self.lang and self.lang not in ("multi", "ch", ""):
            parts.append(self.lang)
        return " ".join(parts)


class Catalog:
    def __init__(self, path: Path | None = None):
        path = path or CATALOG_FILE
        self.path = path
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.schema_version = payload.get("schemaVersion", 0)
        self.source = payload.get("source", "")
        self.models = [self._from_json(item) for item in payload["models"]]
        self._by_key = {model.key: model for model in self.models}
        self._by_file = {model.file_name: model for model in self.models}
        self._by_sha = {model.sha256: model for model in self.models}

    @staticmethod
    def _from_json(item: dict) -> CatalogModel:
        return CatalogModel(
            key=item["key"],
            task=item["task"],
            ocr_version=item["ocrVersion"],
            lang=item["lang"],
            model_type=item["modelType"],
            paddle_model=item["paddleModel"],
            file_name=item["fileName"],
            url=item["url"],
            size_bytes=int(item["sizeBytes"]),
            sha256=item["sha256"],
            dict_file=item.get("dictFile"),
            dict_url=item.get("dictUrl"),
            engine=item.get("engine", "onnxruntime"),
            bundled=bool(item.get("bundled", False)),
        )

    def by_key(self, key: str) -> CatalogModel | None:
        return self._by_key.get(key)

    def by_file_name(self, file_name: str) -> CatalogModel | None:
        return self._by_file.get(file_name)

    def by_sha256(self, digest: str) -> CatalogModel | None:
        return self._by_sha.get(digest)

    def bundled_models(self) -> list[CatalogModel]:
        return [model for model in self.models if model.bundled]

    def dict_file_name_for(self, key: str) -> str | None:
        model = self.by_key(key)
        return model.dict_file if model else None
